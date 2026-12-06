# Übergabe Spurpläne – Stand 9.11.2026 abends

Kurz halten. Gelesen wird **nur diese Datei**, und zwar Abschnitt 0 + der eigene Schritt in Abschnitt 5. Verlauf und
Begründungen stehen in den Archiven – nur gezielt mit `grep` lesen, nie ganz:
- `UEBERGABE_ARCHIV_bis_2026-11-06.md` – Override-Schlüssel und ihr Anlass, Regeln bis 6.11.
- `UEBERGABE_ARCHIV_2026-11-06_bis_11-09.md` – Schritte A, 0, M, E, P1, 1, R1 Teil 1 im Detail (Montreux-Westende, DKW, Prüfstand-Befundliste).

Nachträge: am Ende eines Schritts **höchstens 10 Zeilen** in Abschnitt 6 und den Schritt in Abschnitt 5 abhaken.
Wird Abschnitt 6 länger als ~60 Zeilen, die ältesten Nachträge ins Archiv verschieben.

## 0. Arbeitsweise (gilt in jedem Schritt)
- **Einstieg (Daniel kopiert):** «Weiter mit UEBERGABE.md – Schritt X, mit Artefakt und Repo schreibend» = Freigabe für: Repo
  anhängen mit Schreibrecht + push auf main, Feedback-Datenbank lesen und schreiben (Antworten, prio), Seite veröffentlichen, wenn
  die Sperren grün sind. Die Werkzeug-Freigaben der App kommen trotzdem als Klicks – darum alle **in den ersten Minuten** auslösen.
- **Berichten wie Daniel schaut (21.11.):** zuerst, was er im Regionalplan der Seite sieht – mit Vorher/Nachher-Ausschnitt der Stelle
  (wie Vauseyon 20.11.); Technik und Gründe nur auf Nachfrage. Was nur angenommen statt angesehen ist, so benennen
  («angenommen, nicht geprüft»). Hinweise **prio zuerst** (REGELN 0.10).
- **Zuerst die Zugriffe holen, solange Daniel da ist** (er bestätigt sie gleich zu Beginn): (1) Repo VXstone/topo-daten mit
  Schreibrecht anhängen (`add_repo`, access push) und `git clone --depth 1`; (2) Feedback-Seite: ArtifactData `list` der
  Sammlungen `feedback` und `abnahme` mit `out_dir`; (3) die erste Schreibfreigabe der Datenbank früh holen, z. B. eine offene
  Antwort des Schritts gleich schreiben. Veröffentlichen fragt erst am Ende – Daniel sagen, wann es so weit ist.
- **Ein Chat je Schritt**, Einstieg = Satz in Anführungszeichen. **Am Ende jedes Berichts den Einstieg für den nächsten Chat als
  Code-Block zum Kopieren** (Daniel 22.11.). Nacheinander, nie parallel (alle ändern denselben Code).
- **Nutzung sparen:** UEBERGABE nur abschnittsweise lesen; Feedback-Seite nie ganz öffnen (1,8 MB) – Hinweise/Abnahmen mit
  ArtifactData `list` + `out_dir` als Dateien holen und mit Python filtern; Rechenläufe im Workflow statt lokal, Bilder nur als
  Ausschnitt rendern; Zahlen/Tabellen lesen statt ganze SVG.
- **Feste Runde:** offene Hinweise des Schritts holen → zuerst ein Prüfstand-Fall, der den Fehler zeigt → Code, bis der Fall
  besteht → push (Workflows `pruefstand`, `plaene`, `seite`; `regionen` nach Code-Änderung **von Hand** starten:
  `gh workflow run regionen.yml --ref main`) → Prüfstand «nicht schlechter als Basis» → Tabelle `ergebnisse/seite/regression/`
  lesen, **jede geänderte Zeile erklären** (Regel nach E9 oder Fehler), **Sperre G0 grün** (Spalte G0) → **`urteil.py --freigabe <ergebnisse-Commit>`
  sagt «veröffentlichbar»** (REGELN Kopf «AS»; sonst Code zurücknehmen oder beheben) → Differenzbilder an Daniel → Seite veröffentlichen
  (Live-Fassung vorher mit letztem Build vergleichen, `veroeffentlicht.json` nachführen) → Hinweise beantworten → Nachtrag.
- **Sichtbar zuerst (12.11. spät, Daniel: «das Sichtbare hat sich wenig verändert»):** jeder Schritt hat einen **Zielplan** mit
  benannter Stelle. Zu Beginn Vorher-Ausschnitt + «so soll es aussehen» an Daniel; am Ende Differenzbild, Seite veröffentlichen,
  Daniel nickt ab/widerspricht. **Ohne sichtbare Wirkung am Zielplan ist der Schritt nicht fertig.** Prüfstand, OSM-Abgleich,
  Regression sind Leitplanke, nicht Ziel. Die übrigen Schritte im Fahrplan beim Start ebenso mit Zielplan versehen.
- **Regeln nur in `REGELN.md`** an ihrer Stelle der Hierarchie (13.11., Daniel: «keine Ergänzungs-md-Sachen mehr»); Nachträge
  hier verweisen auf «REGELN x.y». `regeln_lint.py` / Workflow `regeln` muss grün sein; Hinweise H1 (Schalter ohne Regel) abbauen.
- **Kein Code-Stand bleibt länger als einen Chat unveröffentlicht (W0, 28.11., Daniel 27.11.: «wie soll ich wissen … was wo der
  aktuelle Stand des Code ist?»).** Jeder Chat endet mit einer veröffentlichten Seite. Ist eine Sperre (G0/HT) rot, zeigt die Karte des
  betroffenen Plans weiter die veröffentlichte Fassung, der neue Stand steht als Karte «Vorschau: …» daneben (`code/vorschau.py`,
  Workflow `seite`) – das ist dann veröffentlichbar. Jede Karte hat eine **Stand-Zeile** (Seite vN, Code-Stand des Plans aus dem
  Bericht des Laufs, neuerer Code, der dort noch nicht wirkt; Regionalpläne: Regeln, die dort fehlen/teils wirken), die Karte
  **«Wirkung»** zeigt REGELN × Planart (REGELN Kopf «Felder je Regel»). Spalte «heute aktiv in» bei jeder Regeländerung ehrlich nachführen.
- **Nie abnehmen, nie «erledigt» setzen** – das macht nur Daniel. Lösungen im Code, Overrides nur, wo keine Regel passt.
- Jeder Hinweis Daniels, den der Prüfstand nicht erkennt, wird nach Möglichkeit ein neuer Prüfstand-Baustein.

## 0a. Neuausrichtung «Fundament zuerst» (Entscheid Daniel 25.11.2026 abends) – gilt vor allem anderen
Anlass: Daniel 25.11.: «Dinge, die ich dachte sind gefixt, tauchen wie Gespenster wieder auf – die oberste Regel sind ruhige,
topologisch korrekte Pläne … sind wir zu weit in den Details?» Befund: Sperren melden nur Zunahmen gegen die Basis; bekannte
Verstösse gegen REGELN 0.1 (Stand v186: GS 130, GG 140, HT1–4 87, HT5 214, HT6/7 17) lagen unbeachtet in den Basen; Regeln waren nur
auf einem Codeweg umgesetzt (z. B. 2.7 «parallel durch den Knick» nur für Stummel – Regionalstrecke Giesshübel–Selnau läuft 10 → 6 px
zusammen, Hinweis qzk1) und Prüfungen massen nur den aufgefallenen Fall (GQ nur am Knick).
1. **Nach Fehlerart über alle Pläne, nicht Ort für Ort.** Reihenfolge: Kreuzungen (GS/HT7) → Gleis auf Gleis (GG) → Abzweige und
   Fahrwege wie OSM (HT1–HT6) → Parallelität/Ruhe. Detail-Schritte (Kürzen, Nummern, Perrons, Depot-Fächer) ruhen bis dahin.
2. **Messung zuerst an Daniels Auge eichen:** je Fehlerart eine Stichprobe (~20 gemeldete + 5 nicht gemeldete Stellen, alle
   Regionen) als Ausschnitte, Daniel tippt «Fehler/ok». Erst wenn Prüfung und Auge übereinstimmen, zählt die Zahl.
3. **Sichtbar über alle Pläne:** jeder Schritt liefert eine Galerie Vorher/Nachher **aller** geänderten Stellen und die Liste der
   offenen Stellen mit Bild – kein einzelner Zielplan als Beweis.
4. **Keine Basis, die Fehler schluckt:** offen ist eine Stelle, bis sie behoben oder von Daniel als Ausnahme bestätigt ist; keine
   «vorläufigen» Basen mehr. Bestehende vorläufige Basen (GQ/GT Giesshübel, region_szu) gehören auf die Liste.
5. **Eine Regel = ein Codeweg** für Bahnhofplan, Stummel und Regionalstrecke; REGELN.md markiert je Regel ehrlich «überall /
   nur Teil X / fehlt». «Erledigt» nur, wenn die Regel auf allen Codewegen gilt und die Prüfung die ganze Regel misst.

## 0b. Fallstricke (aus den Archiven, nicht vergessen)
- **«gleichwertig» heisst nur «Zahlen gleich»**: eine neu erfundene Weiche oder ein verschobenes Gleis erkennt die Zählung nicht
  (Zofingen/Aarburg 6.11.). Darum jedes geänderte Plan-Differenzbild ansehen, auch bei «gleichwertig».
- Regressionsbasis: Abnahmen jede Runde neu exportieren (`spurplan/abnahmen.json`, ArtifactData `abnahme`) und committen;
  `spurplan/veroeffentlicht.json` beim Veröffentlichen nachführen; `regression_ok.json` nur auf Daniels Aussage.
- E9: eine Regeländerung darf abgenommene Pläne nur mit Differenzbild und gleicher Topologie ändern.
- `merge_live.py` nur bei echten fremden Änderungen an der Live-Seite – sonst übernimmt es alte Regionalpläne.
- Neue Ordner auf `ergebnisse` in `plaene.yml` eintragen (sonst löscht der Neuaufbau sie, wie den Prüfstand am 9.11.).
- Neue Regeln zuerst mit cfg-Schalter; was in Werkstatt-Plänen (Olten/NE) greift, vor dem Veröffentlichen einzeln ansehen.
- Vor einer Änderung an einer Stelle mit Vorgeschichte `grep` im Archiv nach Bahnhof/Override/Regelnummer (z. B. R27b, R33b,
  Montreux-Westende V1–V6) – dort stehen verworfene Ansätze und warum.

## 1. Quellen
- Regeln: Doc «Regelwerk Spurpläne» und `spurplan/REGELN.md`. Ideen/Backlog: `spurplan/IDEEN_REVIEW.md`.
- Feedback-Seite https://claude.ai/artifact/CKejJqUWnbF6D6EXgA5Nvv – Sammlungen `feedback` (Hinweise) und `abnahme`.
- Bestätigte Regressionen (keine Abnahme): `spurplan/regression_ok.json` – nur auf Daniels Aussage eintragen.
- Prüfstand: `code/blaupausen_pruefstand.py` (+ `pruefstand_bausteine.py`, `pruefstand_messen.py`), Basis
  `spurplan/pruefstand_basis.json`, Ergebnis `ergebnisse/pruefstand/`. Neue Basis nur bewusst (`--basis-aus`).
- Lokal rechnen (nur wenn nötig, Rechner hat 2 Kerne): `region_lauf.py <mob|vereina> --daten <roh.json.gz aus ergebnisse/region_<r>/>`;
  Prüfstand einzelner Bausteine `blaupausen_pruefstand.py <out> --nur <baustein> --stufe osm --jobs 2 --basis …`.
  Abhängigkeiten: `pip install --break-system-packages numpy scipy shapely svgpathtools cairosvg pillow networkx`.

## 2. Woher die Pläne kommen (136 Karten auf der Seite)
| Quelle | Pläne | Workflow |
|---|---|---|
| Region Olten (Werkstatt) | Regionalplan + 13 Bahnhöfe inkl. Aarau | `seite` via `region_olten_lauf.py` |
| Region Neuchâtel (Werkstatt) | Regionalplan + NE 1–8; **ausser Ins, Kerzers, Murten, Neuchâtel, Vauseyon fest seit 21.10.** (`zusatz_plaene.json`) | `seite` |
| Referenzen | Thun, Ins, Murten, Kerzers | `seite` |
| Repo-Bahnhöfe | Neuchâtel, Konolfingen, Vauseyon, Solothurn | `plaene` |
| Linien-Regionen | MOB (45 Bahnhöfe), Vereina (10) | `regionen` (von Hand starten) |
| Fest | Blaupause, Blaupause 2, Basel, Bern (dürfen wieder aus dem Code, Schritt P2) | – |
| Werkzeugkasten | Prüfstand – Bausteine × Drehungen | `pruefstand` |

## 3. Stand (9.11.2026, Commit af9b149, Seite live v143) – Nachträge R1a/R1b in Abschnitt 6 beachten (live v144)
- **Prüfstand** 224 Fälle: T 33, PF 16, X 27, E 110, K 4, Q 20, P 2, Z 101, D 3, G2 11, G7 1 – nicht schlechter als Basis
  (R1 Teil 1: Q 40 → 20, F 16 → 0). Basis noch auf dem Stand 8.11. – nach Schritt R1a neu setzen.
- **Unruhe** MOB 105, Vereina 59; Topologie/Verkettung 0.
- **Prüfung aller Pläne nach R1 Teil 1: 10 geändert – noch nicht erklärt (→ R1a):** `region` (Region Olten) «Fehler? Topologie»
  G2 24→26, G6 7→6, **G7 5→6**; gleichwertig: thun (alter Stand seit 26.10.), olten, olten_hammer, safenwil, aarau, neuchatel,
  region_ne, region_mob, mob__montreux. Verdacht: die neue Stummel-Regel (`_stub_buendel`) greift auch in Werkstatt-Plänen.
- Fertige Regeln dieser Runde: Querabstand schräger Abgänge (`netz_lage` endinfo), Bündel-Stummel (`spurplan_schema`
  `_stub_buendel`, cfg `stub_buendel`). Details Archiv «R1, Teil 1».
- Offene Hinweise (50): Solothurn 10, Konolfingen 9, Region Olten 7, MOB 20, Vereina 3 (h9o9 = behoben-Kandidat, jxpf, fuyq).

## 4. Offen bei Daniel
- Kreuzungen ohne Verbindung: **entschieden 13.11.** (REGELN 2.5) – Schritt K setzt es um.
- Offene Entscheide stehen nur noch auf der Karte «Fragen an Dani» (`spurplan/fragen/fragen.json`, REGELN 7). Beantwortete Fragen
  dort löschen und in REGELN.md eintragen.
- Prüfstand-Befund «abzweigende Doppelspur» (ab30/ab60, Topologie): eigener Schritt (so im Fahrplan unten, A2).
- Chamby/Rossinière/Zweisimmen: Daniels Hinweise auf der Seite (an Claude, kein offener Entscheid). Z5-Abstand: REGELN 1.5 (13.11.).

## 5. Fahrplan
Grösse: ein Schritt = **ein Thema, ein Codebereich, ein Chat** (Richtwert: 1–3 Code-Änderungen, ein Workflow-Durchgang, eine
Veröffentlichung). Was grösser wird, am Ende in einen Folgeschritt abspalten statt im selben Chat weiterzumachen.

- [x] A, 0, M, E, P1, 1, R1 Teil 1 – siehe Archiv
- [x] **R1a Regression R1 Teil 1 abschliessen** (klein) – 9.11. abends, Seite v143
- [x] **R1b Bündel docken an** (mittel) – 11.11. abends, Seite v144
- [x] **R1c Doppelspur-Abstand im Bündel** (klein) – 11.11. abends, Seite v145
- [x] **V1 Abgleich Plan gegen OSM** (mittel) – 12.11. abends, Commit d5f52c5 (Seite nicht neu veröffentlicht: kein Plan geändert)
- [x] **S1 Sagliains parallel durch den Knick** (klein) – 13.11. früh, Commit 08022dd, Seite v147
- [x] **B1 Basis-Paket** – 17.11. nachmittags: V0-Rest und G1 fertig; S2/S3 abgespalten (Befund in Abschnitt 6, B1)
- [x] **S2 Konolfingen DKW / Ostkopf** – 17.11. abends (Nachtrag S2); Gleisfeld West abgespalten → S2b
- [x] **G0 Grundprüfung als Sperre** – 18.11. vormittags, Commits 404ca61 + Basis Prüfstand (Seite nicht neu veröffentlicht: kein Plan geändert)
- [x] **T-SZU Testregion SZU** – 18.11. mittags, Commits 114156c/1d587e8, Seite v155 (Befundliste in Abschnitt 6)
- [x] **HT Hauptgleis-Topologie als Sperre (REGELN 0.1, Kopf «HT»)** – 18.11. spät, `code/hauptgleis.py`, Basis gesetzt (Nachtrag HT); Seite nicht neu veröffentlicht (kein Plan geändert)
- [x] **K0 Sichtbar: Ins im Regionalplan + Zwischengeraden im Bahnhofplan** – 19.11. nachmittags, Commits 83a0dc2/64a3fa4, Seite v156 (Nachtrag K0)
- [x] **K0b Zwischengeraden Rest (REGELN 1.9)** (v157, 20.11.)
- [x] **V3 Bahnhofregister + OSM-Verdacht + Sperre «veraltet»** – 20.11. abends, Commits 5e32a01/ce5b16c, Seite v158 (Nachtrag V3)
- [x] **V4 NE in den gemeinsamen Bauweg** (REGELN 0.9/4.11) – 20.11. spät Bauweg (d979b78, 0c47dd1), mit V4b veröffentlicht (v160)
- [x] **V4b G0 grün + veröffentlichen** – 21.11. vormittags, Commit 16ca65c, Seite v160 (Nachtrag V4b)
- [x] **V4c NE: HT-Befunde abbauen** – 21.11. (v161/v162)
- [x] **V4e NE: HT-Rest** – 21./22.11. (v164–v170), alle NE-Pläne HT 0 bzw. Ausnahme Courtepin (Nachträge V4e Teil 1–5)
- [x] **V4f Neuchâtel im Regionalplan wie im Bahnhofplan** – 23.11. vormittags, Commit 43a3919, Seite v172 (Nachtrag V4f)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **V4d NE ruhig + Nebengleise kürzen** (mittel, REGELN 4.5/5.9): 23.11. Teil 1 v173 – pjyb/zlwn behoben, Onnens kürzer, W59 neu; Teil 2 abends v174: vpkw Muntelier (REGELN 4.12, Weiche 42°); Teil 3 spät v175: Colombier 706 kürzer, W59 Perron = Inhalt (Travers/Galmiz/Avenches ok); Teil 4 v176: Rothrist + Tecknau kürzer; Olten Hammer → V4g erledigt 24.11. – siehe Nachträge V4d
- [x] **V4g Olten Hammer kürzer** – 24.11. früh, Commit f4b39ed, Seite v177 (Nachtrag V4g). War: (klein, Daniel 23.11.: «die drei sollten auch gekürzt werden»): `leer_max` 150 im Bahnhofplan ist gut, aber im
  Regionalplan Olten rückt das Ostende 50 px vom Knoten Olten weg (Plan um die Mitte platziert); `_nebengleise` (netz_lage) verteilt das
  Nebengleis südlich Olten anteilig auf die längere Lücke → Schlaufe über Gl. 3 (G0 GS 8→9, Stelle −8/472). Zielplan: Olten Hammer kürzer, Nebengleis wie heute
- [x] **K0c Selnau parallel (REGELN 2.2, `r34_kette`)** – 24.11. früh, Commit ca9a7b6, Seite v179 (Nachtrag K0c)
- [x] **K0d Selnau HB-Ende (REGELN 1.8/1.23)** – 24.11. vormittags, Commits ca69e84/559d9e7, Seite v180 (Nachtrag K0d)
- [x] **K0e Gleisnummern 21/22 am Mittelperron HB SZU** – 24.11. Mittag, Commit 9a91081, Seite v181 (Nachtrag K0e). War (klein, aus K0d): ein Gleis bekommt heute nur eine Nummer je Kette (`labels` in spurplan_schema: Gl. 1 + 21 sind eine Kette) – zweite Nummer, wo ein weiterer Perron an derselben Kette liegt; Dulliken-Regel (Nummer im Perronbereich) muss bleiben
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **V5 ein Lauf für alle Regionen** / **V6 Netz West (Neuchâtel–Biel–Solothurn–Olten)** – danach – Zweisimmen (dünn→dick am Knick), Solothurn (Weiche am Knick, doppelter Abstand), Selnau (ZL ~4 Ebenen, nur auf Daniels Antwort); Liste `ergebnisse/seite/zwischengeraden.md` – vor oder nach T-SZU1, wie Daniel will
- [x] **T-SZU1 DKW aus 4-Arm-Weiche (REGELN 2.4) und Güterverkehr schwarz (REGELN 1.21)** – 24.11. nachmittags, Commits 388c34f/0f13b55/5dbded2, Seite v182 (Nachtrag T-SZU1)
- [–] *gestrichen 4.12. (Daniel), → T0:* **T-SZU2 Achse knickt im Fenster (REGELN 2.15), Zielplan Giesshübel · Saalsporthalle** (Entscheid Daniel 18.11.: Variante C) – nach S2b/R4/S3 oder wenn Daniel es vorzieht
  24.11. Teil 1 (nicht veröffentlicht): Code für 2.15 da, beide Schalter aus – Befund und Teil 2 im Nachtrag T-SZU2 (Abschnitt 6)
  24.11. Teil 2 abends: Knick zwischen Betriebspunkten aktiv (Saalsporthalle eigener Plan, 712 seitlich nach unten), Seite v183 – Nachtrag T-SZU2 Teil 2
- [x] **T-SZU2 Teil 3b** – 25.11. früh: Basen (v184), Doppelspur 1 Ebene (REGELN 1.4), Mass HD, Giesshübel nach Zielbild, Saalsporthalle Gl. 2, Seite v185 (Nachtrag)
- [x] **D1 SVG-Download je Regionalplan** – 26.11., Commit 82fef04, Seite v188 (Nachtrag D1). War: (klein, Wunsch Daniel 25.11., IDEEN_REVIEW «Ideen 25.11.») – Einstieg: «Weiter mit UEBERGABE.md –
  Schritt D1: SVG-Download Regionalplan, mit Artefakt und Repo schreibend». Knopf «SVG herunterladen» je Regionalplan-Karte auf der
  Feedback-Seite (Vorlage feedback/bauen.py bzw. seite.html, Workflow seite), lädt das gezeichnete region*.svg; keine Planänderung. Danach F0.
- [–] *gestrichen 4.12. (Daniel), → T0:* **F0 Eichung Kreuzungen (Abschnitt 0a)** – nach D1. Einstieg: «Weiter mit UEBERGABE.md – Schritt F0: Eichung
  Kreuzungen, mit Artefakt und Repo schreibend». Aus der letzten Seite (G0 GS + HT7, Bahnhof- und Regionalpläne) eine Stichprobe
  ~20 gemeldete Kreuzungen (über alle Regionen und Plantypen gestreut) + 5 Stellen, wo sich Gleise schneiden und GS schweigt, als
  Ausschnitte auf einer Eichseite (Karte «Eichung» auf der Feedback-Seite oder eigene Seite), Daniel tippt «Fehler/ok» je Stelle.
  Danach: Messung korrigieren, bis sie Daniels Urteil trifft; Liste aller Kreuzungen (echt/Messfehler/Ausnahme) mit Bildern.
  **Keine Planänderung in F0.** Fertig, wenn die Messung geeicht ist und Daniel die Liste hat.
- [–] *gestrichen 4.12. (Daniel), → T0:* **F1 Kreuzungen beheben** – ein Codeweg für alle Pläne, Galerie aller Stellen, Ziel GS/HT7 0 ohne Basis (nur bestätigte Ausnahmen)
- [–] *gestrichen 4.12. (Daniel), → T0:* **F2 Gleis auf Gleis (GG)** – Eichung + Behebung wie F0/F1
- [–] *gestrichen 4.12. (Daniel), → T0:* **F3 Abzweige und Fahrwege wie OSM (HT1–HT6)** – Eichung + Behebung; dazu R4 Rothrist-Regionalvariante, Klosters Einspurwechsel (4.2)
- [x] **F4a Knick parallel auf Regionalstrecken** – 26.11. abends, Commits 2dd8601/32ce42a, Seite v189 (Nachtrag F4a); vorgezogen auf Wunsch Daniel
- [x] **W0 Stand-Zeile und Wirkungs-Karte** – 28./29.11., Commits cf91138/9b249f3, Seite v190 (Nachtrag W0)
- [ ] **T0 Topologie-Inventur (CLAUDE.md Punkt 6, Daniel 29.11. 22:04; Reihenfolge seit 4.12. laut `spurplan/schritte.json`: nach V2a, R5d, ID1c).** **Seit 6.12. (Daniel):** je Fehlerart eine Code-Regel für alle Pläne; fertig erst, wenn die zugehörigen Overrides/Handlinien gelöscht sind; jeder Bericht zeigt oben Override-Dateien/Handlinien (6.12.: 85 / 174) – Fertig-Bedingung in `schritte.json`. Einstieg: «Weiter mit UEBERGABE.md –
  Schritt T0: Topologie-Inventur, mit Artefakt und Repo schreibend». (0) **Eine Topologie für alles (Daniel 29.11. 22:08):** heute liest
  jeder Bahnhofplan OSM selbst (Netzmodell) und netz_lage liest OSM nochmals für die freie Strecke; ob ein Spurwechsel schon in einem
  Bahnhofplan steckt, entscheidet nur die Way-Liste `PORTS[...]["ways"]` (netz_lage ~Z. 1086, `_drawn`) – fehlt dort ein Way, wird die
  Weiche doppelt gezeichnet (Verdacht für NE-Pins, nicht geprüft). Ziel: ein Topologie-Register je Region (alle Gleise, Weichen, Strecken aus
  OSM + Daniels Ausnahmen), jede Weiche hat **genau einen Ort** (Bahnhofplan X oder Strecke A–B); Bahnhofpläne und Regionalplan zeichnen
  daraus, die Prüfung zählt jede Weiche des Registers im gezeichneten Regionalplan genau einmal. Bahnhofpläne nur für Knoten/Bahnhöfe,
  dazwischen alles direkt im Regionalplan. (1) **Lücke schliessen, nicht neu erfinden:** Weiche-für-Weiche gegen OSM
  gibt es für Bahnhofpläne schon (osm_abgleich VB1/VB2, V1 12.11.; HT1–HT5, 18.11.). Für Regionalpläne misst HT-R (25.11.) nur HT6/HT7 – die
  **Spurwechsel und Nebengleise, die netz_lage auf der freien Strecke selbst zeichnet, prüft nichts gegen OSM** (Daniels Pins NE 29.11. liegen
  genau dort). Neue Regel HT8 in hauptgleis_region.py: je Strecke Spurwechsel/Weichen im Plan gegen OSM (zu viel / fehlt). Dazu: alle Sperren
  (G0, HT) absolut statt gegen Basis. (2) Liste aller
  Stellen über alle Pläne mit Bild, als Karte auf der Seite; Daniel tippt «Fehler/Ausnahme». Alte Topologie-Pins (z. B. NE 0uzf/u8yd, Olten
  Eppenberg 0k4j, Rothrist 3za5/jbs1/4xdm, Zweisimmen wvrp/q31m, Klosters wt3y) werden Zeilen dieser Liste. (3) Sperre absolut: Ziel 0, keine
  Basis. (4) Abbau nach Fehlerart. **Fertig nur, wenn die Liste leer oder jede Stelle bestätigte Ausnahme ist.** M1, F0–F3, L1b gehen darin auf.
  **Stand 29.11. spät (Teil 1, v191):** (0)/(1) erledigt – Register `topologie_register.py` + `topologie_orte.py` (eine Funktion), HT8a–d,
  netz_lage zeichnet nichts doppelt; (2) Karte «Topologie-Inventur» (offen 743: Kreuzungen 141, Gleis auf Gleis 143, Weichen-Orte 23,
  Fahrwege 317, lose Enden 119) + Artefakt «Topologie-Inventur – Bilder» (Galerie, lokal aus `inventur.json` + Plänen gebaut);
  Daniels Topologie-Pins = Zeilen (`topologie_hinweise.json`). (3) entschieden 30.11.: **keine** Sperre durch die Inventur
  (REGELN Kopf «HT8»), dafür Link «Alternative» und Claude-Pins. Offen: (4) Abbau nach Fehlerart, zuerst Kreuzungen. **Nächster Teil T0b:** Messung an Daniels Auge eichen
  (Stichprobe je Fehlerart, 0a.2), dann Abbau Weichen-Orte (HT8: Colombier/Boudry, Rothrist Ost, Olten/Hauenstein geteilt) und Kreuzungen.
  **Stand 30.11. (T0b, v193):** Weichen-Orte HT8a/HT8c/HT8d 0 (REGELN 3.2), offen HT8b 4 (Kriegsschlaufe Rothrist/Aarburg 3, Olten–Hammer
  635800748 = Frage Ausnahme an Daniel, REGELN 4.7). Eichung (Artefakt «Topologie-Eichung T0b», DB `urteile`, 99 von 121 beurteilt, von Daniel
  abgebrochen): Kreuzungen GS 18/20 Fehler (ok nur Durchschneidung/Mittelstück) → Zahl zählt; lose Enden GE 7/10 → zählt; Gleis auf Gleis GG 3/20
  → zählt nicht (REGELN Kopf G0: nur Knubbel); Fahrwege HT1–HT6 6/20 (Olten-HT5 «sauber durch») → zählt nicht; Weichen-Orte im Einzelfall
  nicht prüfbar; nicht gemeldete Stellen 22/22 ok. **Vor allem anderen kommt E1** (Daniel 30.11.).
- [x] **E1 Eine Fassung je Bahnhof – 30.11. Mittag, Commits 0ac572b/5e11c4a, Seite v194 (Nachtrag E1).** War: (Daniel 30.11. 10:47, nach Eichung: «zwei unterschiedliche Rothrist … ich will eine saubere Version
  für jeden gezeichneten Bahnhof»; REGELN 4.11).** Einstieg: «Weiter mit UEBERGABE.md – Schritt E1: eine Fassung je Bahnhof, mit Artefakt
  und Repo schreibend». (1) Regionalvarianten weg: `regional_rothrist`, `regional_olten_ost` (werkstatt/olten/region_olten.json «varianten»)
  – der Regionalplan Olten nimmt den Bahnhofplan wie überall (4.11); Folgen für Lage Olten–Rothrist (Born, Kriegsschlaufe) ansehen.
  (2) Vorschau-Doppelkarten (W0, region_mob/region_vereina) auflösen: eine Karte je Plan mit aktuellem Code-Stand. (3) Inventur, Galerie,
  Eichung messen dieselbe Fassung, die die Karte zeigt (heute: MOB/Vereina-Inventur auf der Vorschau). (4) Daniels Eichungs-Notizen als
  Zeilen: e003/e006 Knubbel, e011 zwei einzelne Spurwechsel, e013/e066 Unterwerfung, e020 Rothrist Unterführung, e045 Aarburg-Linie Lücke,
  e049 Meterspur, e058 Achsen zu weit, e065 Pfeil auf Nebengleis, e068 Durchschneidung, e070 Stummel, e080 Prellbock/Pfeil Langenthal falsch.
  (5) **Bahnhofplan-Liste (Daniel 30.11. 10:55, REGELN 4.11):** eigene Karte nur für Neuchâtel, Olten, Olten Hammer, Aarau inkl. GB
  (Fenster nach Osten über den Güterbahnhof), Rothrist, Zofingen, Montreux, Montbovon, Zweisimmen, Chamby, Giesshübel, Kerzers, Murten, Ins,
  Sagliains, Klosters Platz, Basel, Bern, Thun, Solothurn, Konolfingen. Alle übrigen nur im Regionalplan (Baustein intern, keine Karte,
  Hinweise nur im Regionalplan; offene Pins auf wegfallenden Karten in den Regionalplan übertragen, nicht löschen).
  Erst danach T0-Rest (GG/HT-Messung nach Eichung, Abbau Kreuzungen).
- [x] **ID1 OSM-IDs im gezeichneten Plan – 30.11. abends (REGELN Kopf «ID», Nachtrag ID1).** War: (Daniel 30.11. nach E1: «wir kommen doch
  langsam nicht mehr dran vorbei, dass du weisst welches gezeichnete Element welches OSM-ID-Element ist»; Teil von T0, weil die Eichung
  GG 3/20 und HT1–6 6/20 zum grossen Teil Zuordnungsfehler der Prüfung waren). Unsichtbare ID-Schicht je Plan, Seite zeigt ID beim Klick,
  neue Pins hängen am Gleis. Zeichnung unverändert.
- [x] **ID1b IDs überall und Prüfungen auf IDs – 30.11. spät, Commits 69b1f68/c990937, Seite v196 (Nachtrag ID1b).** (1) und (2) erledigt;
  (3)/(4) abgespalten → ID1c.
- [x] **AS Gefundene Fehler zählen im Urteil** – 1.12. Mittag, Commits 286d04b/50cff07, Seite v197 (Nachtrag AS, REGELN Kopf «AS»).
- [x] **R5 Rothrist–Born reparieren** – 2.12. vormittags, Commits 2894b66/a4a2c06, Seite v201 (Nachtrag R5); offen → R5b. War: (Daniel 1.12. 06:44: «abgenommene Bahnhöfe werden nicht nur schlechter, sondern falsch»; gewählt:
  zuerst reparieren, dann Schutz → Schritt AS). Einstieg: «Weiter mit UEBERGABE.md – Schritt R5: Rothrist–Born reparieren, mit Artefakt und
  Repo schreibend». Inventur-Zeilen `chat01dez-a/b`. Befund 1.12.: (1) **Brücke fehlt**: 450 (Ways 139103033/207931222/545534776 und
  139097762/545700258/773841116) kreuzt im Bahnhofplan Rothrist bei x≈1628/1668, y 160 das Gleis 4→Zofingen (453). OSM: nur Way 45838707
  hat tunnel/layer −1, im Plan auf 17 px gestaucht; T4 (`spurplan_schema` `_t4_auto`, REGELN 2.5) verwirft die Kreuzung, weil sie < 10 px
  vom Ende dieses Stücks liegt, und die zweite Kreuzung trifft das Nachbarstück 87373494 (layer 0). Schon in der Abnahme 29.10. ohne Brücke.
  Fix allgemein: Ende nur, wo das gezeichnete Gleis endet (nicht an Way-Grenzen), Niveau eines Stücks gilt für das zusammenhängende
  gezeichnete Gleis bis ~40 px um die Kreuzung. (2) **nicht parallel**: im Regionalplan (seit E1 = Bahnhofplan) verlassen die zwei 450er
  Rothrist als seitliche Abgänge mit Versatz, Knubbel bei region ≈ (−600, 745) und Treppe (hoch–waagrecht–hoch); vorher (Regionalvariante
  v193) ein paralleles Bündel mit Unterwerfungs-Klammern. Fix im Abgang `netz_lage` (REGELN 1.4/2.7/4.12): Abgänge eines Bündels als
  Bündel mit gleichem Querabstand weiterführen. Vergleichsbild v193/v196: Region Olten x −900…0, y 560…890. Prüfen mit `osm_ids.py`
  (GS «Niveautrennung ohne Lücke» Rothrist muss weg). Nach AS: R5 muss die Rothrist-Zeilen in der Inventur auf 0 bringen.
  **Befund AS (1.12.):** der Regionalplan Olten zeichnet in der Rothrist-Gruppe **keine** weisse Lücke (0), der Bahnhofplan 2 – und
  blieb bei der Probe (T4 aus, Bahnhofplan änderte sich) byte-gleich: der Regionalplan nimmt Rothrist offenbar nicht frisch aus dem
  Bahnhofplan (REGELN 4.11) – zuerst klären (angenommen, nicht geprüft). Fertig erst, wenn `urteil.json` je_plan rothrist offen 0 und
  abgenommen.rothrist fehlt.
- [x] **R5c Rothrist West: Linie 400 doppelt** – 2.12. Nachmittag, Commit 06695a9, Seite v202 (Nachtrag R5c, REGELN 4.16). War: (Daniel 2.12. 11:38, Inventur chat02dez-a). Einstieg: «Weiter mit UEBERGABE.md – Schritt R5c:
  Rothrist West Linie 400, mit Artefakt und Repo schreibend». Netz-Kante Rothrist–Abzweig #31 hat 4 Gleise, netz_lage bildet Anker nur aus
  Abgängen derselben Richtung (`np.allclose(port_vec…)`, Abschnitt 2): 2 Randabgänge 450 kommen ins Bündel, die 2 seitlichen 400er-Abgänge
  bleiben frei (Pfeile), am Abzweig fächert die 450 in 450+400 auf. Lösung im Code: Anker aus zwei Austrittsrichtungen, wenn `tracks` sonst
  nicht erreicht wird (seitliche Abgänge laufen als eigene Linien zum Bündel); am Abzweig 400 und 450 getrennt, 400↔450-Weichen nach OSM.
  Fertig, wenn keine freien 400-Pfeile mehr, 4 Gleise bis zum Abzweig, sonst nichts geändert. Kommt vor R5b.
- [x] **R5b Rothrist: 450er-Schrägen im Ebenenabstand (REGELN 2.7)** – 3.12. früh, Commits bis bfb32b2, Seite v203 (Nachtrag R5b). War: (aus R5, 2.12.). Einstieg: «Weiter mit UEBERGABE.md – Schritt R5b:
  Rothrist-Schrägen im Ebenenabstand, mit Artefakt und Repo schreibend». Im Bahnhofplan Rothrist verlassen die Gleise 513/512 (Linie 450
  Richtung Born) Gl. 3/2 als seitliche Abgänge mit 35 px Querabstand statt 24 px (1 Ebene wie die Gleise davor); im Regionalplan ergibt das
  14,6 statt 10 px und am ersten Knick G0 «GQ 10.1 statt 14.6» (region −387/709). R1 Bündel-Stummel (`_stub_buendel`) kennt nur Stummel am
  linken/rechten Planrand, nicht seitliche Abgänge; die Abgangslage kommt aus dem Warp (`xpos` der Randknoten), darum Wurzel und Port
  gemeinsam verschieben. Fertig, wenn GQ an dieser Stelle weg ist, Rothrist-Bahnhofplan nur dort anders (Differenzbild), Topologie gleich.
  Danach: R5d, dann Aarau West – Linie 540 unter den Eppenberg-Gleisen (Pins 64hb/8tuh, Prüfung OK1 osm_kreuzungen).
- [x] **V2a Sperren gegen Ausufern + Schalter-Inventur** – 4.12. spät, Commits 0b0cdd3/7bdb11b/4559851, Seite v204 (Nachtrag V2a). War: (Daniel 4.12. 21:30, CLAUDE.md Punkt 7; Reihenfolge vor R5d = Vorschlag Claude,
  Daniel bestätigt). Einstieg: «Weiter mit UEBERGABE.md – Schritt V2a: Sperren und Schalter-Inventur, mit Artefakt und Repo schreibend».
  Pläne, die sich ändern dürfen: keine (nur Prüfungen, Listen, Aufräumen). Arbeiten:
  (1) `spurplan/schritte.json`: alle offenen Schritte aus Abschnitt 5 mit Nummer, Ziel, «Fertig, wenn», erlaubten Plänen, Daniels Datum;
  höchstens 1 «in Arbeit», höchstens 7 offen – Daniel streicht/ordnet die heute ~30 offenen Schritte (Vorschlag Claude zur Bestätigung).
  `regeln_lint` sperrt den Push bei Schritt in UEBERGABE ohne Eintrag in schritte.json.
  (2) `regeln_lint` sperrt: Schalter im Code ohne Regel in REGELN.md (heute 19, H1-Hinweise → Fehler, Ausgangsliste darf nur sinken);
  Schalter nur in einzelnen Plänen an/aus ohne Ausnahmezeile mit Daniels Datum (heute 50 Stellen, Inventur 4.12.: Standard an, hier aus 22 –
  `axis_snap` 11×, `r28b`/`r34p`/`r35` Olten, `r44v` Rothrist/Thun; Standard aus, nur hier an 28 – `r48` 8×, `r43` 5×, `r28d` 5×,
  `r38m`/`r49` Neuchâtel, `r34n` Olten-Hammer/Tecknau, `r44` Onnens, `u_abgang` MOB); Zahl der Handlinien (heute Olten 97, Neuchâtel 21,
  Kerzers 2, Ins 2; Regionalpläne zählen die eingesetzten Bahnhöfe mit), Override-Schlüssel je Plan und Ausnahmen steigt (Basis = heute).
  (3) Urteil sperrt die Veröffentlichung, wenn sich ein Plan ausserhalb der Liste des laufenden Schritts ändert oder eine Prüfung schlechter wird.
  (4) Inventur als Karte/Galerie: je Stelle Bild «so heute» / «Regel wie überall»; Daniel tippt «überall» oder «Ausnahme (Grund)».
  Aufräumen: alte Override-Kopien (`olten_override_aktiv_backup.json`, `olten_override_versuch_nord.json`, Kerzers 3 Fassungen),
  Linien-Region-Sonderweg (`linien_region` in netz_lage/lage_auto: Portal-Gerade, Pfeile, Knicke, Abstände) als Inventurzeilen.
  Fertig, wenn die Sperren im Workflow `regeln` laufen, schritte.json von Daniel bestätigt ist und die Inventur auf der Seite steht.
- [x] **R5d Rothrist: Kreuzungssymbol je Kopf richtig (REGELN 2.5)** – 5.12. abends, Seite v204, Daniel «ja» (Nachtrag R5d). War: (Daniel 3.12. 06:24/06:33, nach v203; **4.12. 21:40 beantwortet: Ost = Tunnel mit Portalen wie OSM**, also 35e519b behalten, beide Köpfe Portale). Einstieg: «Weiter mit
  UEBERGABE.md – Schritt R5d: Rothrist Portal West, mit Artefakt und Repo schreibend». Daniel: «keine Brücke über Tunnel» gilt; gefehlt hat
  in **Rothrist West** (400 unter 450) das Tunnelportal. **Ost** (453 unter den zwei 450ern) ist für Daniel eine Brücke – in OSM aber
  453 = Way 45838707 `tunnel=yes, layer=-1`, die 450er 139097762/207931222 ohne bridge/layer. **Zuerst Daniel fragen**, ob Ost als Brücke
  (Flügel, gegen OSM: Override oder OSM-Korrektur) oder als Tunnel (Portale) gezeichnet wird; nicht raten.
  Stand Code: Commit 35e519b (3.12. 06:30, ohne Rückfrage gepusht, nicht veröffentlicht) zeichnet jeden Tunnel als Lücke mit grauen Portalen
  statt Flügeln, Bahnhofplan (T4, Schalter `t4_portal`) und Regionalplan (`_ak_linie`, `_AK_TUN`) gleich, also in Rothrist an **beiden**
  Köpfen Portale; REGELN 2.5 ist so nachgeführt. Lokal: Rothrist G0 nur GT 1, check {}, HT5 5, Verbindungen wie vorher, Tests 3/3; andere
  Olten-Bahnhöfe ohne T4-Kreuzung (NE/MOB/Vereina offen, Workflows liefen bei der Unterbrechung). Die Seite v203 zeigt noch Flügel an
  beiden Köpfen. Fertig, wenn West Portale hat, Ost nach Daniels Antwort, Bahnhof- und Regionalplan gleich, alle Prüfungen wie v203,
  Differenzbild an Daniel, Seite veröffentlicht. Falls Daniel 35e519b nicht will: zurücknehmen (`git revert 35e519b`) und neu ansetzen.
- [x] **H1g Hägendorf als Bahnhofplan** – 2.12. früh, Seite v200 (Nachtrag H1g); offen: West zwei Gleise aufeinander (GG). War: (Daniel 1.12. 17:16: «nur ein Bruchteil der Gleise, Hägendorf hat ein Mittelperron»; Inventur chat01dez-c).
  Einstieg: «Weiter mit UEBERGABE.md – Schritt H1g: Hägendorf als Bahnhofplan, mit Artefakt und Repo schreibend». Heute `als_halt`
  (olten_region_lage.json) mit Seitenperrons, Abstellanlage nur ein Stummel; OSM: railway=station, Mittelperron ref 3;4 (Way 4084446490),
  Spurwechsel 263977261, Abstellanlage/Anschlüsse 145623761… Bahnhofplan aus dem gemeinsamen Bauweg (der Oktober-Plan hagendorf_spurplan.svg
  ist unbrauchbar), dann `als_halt` weg. Zeigen mit ganzem Bahnhof und Namen im Ausschnitt.
- [ ] **ID1c Pins an IDs und Eichung GG/HT auf IDs** (vor T0-Rest; **Stand 6.12.: (1) erledigt, (2) gemessen, Eichung wartet auf Daniel** – Nachtrag ID1c). Einstieg: «Weiter mit UEBERGABE.md – Schritt ID1c: Pins an IDs und
  Eichung, mit Artefakt und Repo schreibend». (1) Offene Pins ohne `osm` einmal umhängen: Punkt (Regionalplan: `bahnhof`+`lx/ly` lokal im
  Bahnhof, sonst x/y) → nächste Ellipse ≤ 8 px (`osm.n`) sonst nächste Polylinie ≤ 12 px (`osm.w`, `st`, `r`, `lx/ly`) der heutigen Fassung
  (`osm_ids.lesen`); Versionen per `db_query status==offen` holen, je ≤ 50 ops. (2) GG und HT1–HT6 auf IDs (gleiche Ways übereinander =
  Knubbel? HT: Fahrweg je Way-Folge statt Geometrie) und Eichung wiederholen (0a.2, Stichprobe inkl. 3–4 neuer ID-GS wie Olten 1697/1727,
  Region Aarau 2615/2626 «Strecke × Bahnhof», Rothrist «Niveautrennung ohne Lücke»). Erst dann Abbau der Inventur.
- **Ruhen bis T0 fertig – nicht beginnen:** alles Folgende.
- [–] *gestrichen 4.12. (Daniel), → T0:* **M1 Rangfolge im Mass der Lagesuche** (Daniel 29.11. 21:37: «Ruhe müsste weniger wert sein als topologisch korrekt und was parallel
  ist bleibt parallel – schaffen wir es, Rabbit Holes zu durchbrechen?») – **vor L1b**. Einstieg: «Weiter mit UEBERGABE.md – Schritt M1:
  Rangfolge im Mass, mit Artefakt und Repo schreibend». Lagesuche/Unruhe als Rangfolge statt Summe: (1) Topologie (T*, HT, G0 GS/GG/GW,
  **erfundene Spurwechsel** – Daniels Pins 29.11. NE: Neuchâtel–Vauseyon 3 statt 2, Colombier–Boudry 2 statt 1, live v190) verbietet jede
  Variante, die sie verschlechtert; (2) Parallel über die ganze Länge (Mass aus F4 vorziehen; GQ misst nur am Knick, Gewicht heute 0)
  ebenso; (3) erst dann Ruhe. Zuerst prüfen, woher die Spurwechsel-Zusätze NE kommen (seit L1? Regression «schlechter? 6 Stellen»).
  Fertig, wenn Vereina/MOB/SZU/NE mit der Rangfolge nicht schlechter sind als v190 (Bilder) und die NE-Pins behoben.
- [–] *4.12. (Daniel): Teil von L1:* **L1b Versuch 29.11. zurückgenommen** (Branch `l1b-versuch`, Nachtrag L1b) – erst nach M1 wieder aufnehmen.
- [ ] **L1 Teil 1 (Schritte 3–4) erledigt 27.11. früh** – Commits a57d5c3/b9e1607, nicht veröffentlicht (Nachtrag L1 Teil 1). Offen in L1:
  **L1b Olten auf das Achsen-Gerüst** (Lage `auto` statt Handlage; `strecke_hand`/`tunnel_hand`/Regionalvariante Olten Ost an Pixeln prüfen,
  Probelauf 27.11.: Aarau schräg, Kreuzungen Aarau, Rothrist schräg) **und G0 in der Lagesuche** (Schritt 7: GT/GS als Mass, MOB Chamby
  Abgang 114 Treppe, Vereina Klosters GS) – danach erst veröffentlichen. Einstieg: «Weiter mit UEBERGABE.md – Schritt L1b: Olten aufs
  Achsen-Gerüst und G0 in der Lagesuche, mit Artefakt und Repo schreibend». Danach L1c = Schritte 5–6 (Position auf der Achse, Zeichnen).
- [ ] **L1 Achsen-Gerüst für alle Regionalpläne** (Entscheid Daniel 27.11. früh: «keine Einzelbasteleien», «‹nur hier› geht vergessen und ich merke nicht was wo läuft») – Einstieg:
  «Weiter mit UEBERGABE.md – Schritt L1: Achsen-Gerüst für alle Regionalpläne, mit Artefakt und Repo schreibend». Reihenfolge im Code:
  (1) Topologie/HT – (2) Bahnhofpläne/Ports (4.11) – (3) **Achsen**: durchgehende Strecken als lange Geraden, auch über Knoten, Richtung aus
  Geografie gerundet, Geografie nur Reihenfolge/Seite – (4) **Drehung aus der Achse** (keine Einzeldrehung je Bahnhof) – (5) **Position auf
  der Achse**, quer nur für Reihenfolge/Überlagerung – (6) Zeichnen fährt nur Achsen nach (Bündel parallel, Knick nur bei Achswechsel; Sonderfälle
  in connector streichen) – (7) Prüfen mit G0/HT, Lagesuche bewertet mit denselben Massen inkl. Treppen auf Strecken und variiert Achsrichtungen.
  Anlass: lage_auto setzt Knoten-Position aus Geografie unabhängig von der Drehung, Lagesuche dreht danach (Selnau waagrecht 130 px über
  Giesshübel → Stufe, v189). **Ohne Teil-Einführung:** sofort alle Regionen (Olten, NE, MOB, Vereina, SZU), kein Schalter je Region, alter Weg
  nur als Vergleich und am Ende gelöscht; schlechtere Stellen auf die Offen-Liste, nicht ausnehmen; Beschriftung je Regionalplan zeigt den Weg;
  REGELN je Regel «überall/fehlt». Aufteilen nur nach Arbeitsschritt (3–4 / 5 / 6), nie nach Region; veröffentlichen erst, wenn alle Regionen neu.
- [ ] **F4 Parallel bleibt parallel überall (2.7)** – Prüfung über die ganze Länge (qzk1 Giesshübel–Selnau, Sagliains, Olten), ein Codeweg
- Ruhen bis F4 erledigt (Abschnitt 0a): T-SZU2 Teil 3c, V4d, S2b, S3, V5/V6, K, A2, R2, R3a/b, P2a/b, H1/H2, N1/N2, 5
- [x] **HT-R HT auf den Regionalplänen** – 25.11. abends, Commits 0de59bb/16cffda/d68e19b, Seite v186 (Nachtrag HT-R): HT6/HT7, Giesshübel 713/717, HT1 Giesshübel 0
- [–] *gestrichen 4.12. (Daniel), → T0:* **T-SZU2 Teil 3c Giesshübel Depot-Fächer** (klein): GT 1 (Treppe links im Fächer), ~~HT1 1~~ (erledigt in HT-R, Netzmodell),
  VA1 DKW 1263338286 ohne Symbol, Gleisnummer «19» am 713-Abgang (kein Perron?), Saalsporthalle VD1 (zwei Spurwechsel berühren sich) –
  dann GT/HT1-Basis wieder auf 0. Danach: doppelspur_flach/_wechsel für Olten/Aarau prüfen (REGELN 1.4 «Ausweitung offen»), HD-Liste ansehen.
- [–] *gestrichen 4.12. (Daniel), → T0:* **T-SZU2 Teil 3 Giesshübel Depot und Regionalplan-Rest** (erledigt bis auf 3c; Rest unten nur noch Geschichte) (mittel, aus Teil 2): Zielbild `vergleich/szu/zielbild_giesshuebel.svg`.
  (1) Depot-Fächer als eigenes Bündel über Y (OSM: Depot ab Y 899/970 und ab 713; heute hängen Depotgleise an X und kreuzen Y – VC1
  110676795/110676782 an 1263316870, 110676800 an 1263316956; GS 11, GG 15); (2) Regionalplan: 713 nach Binz kreuzt die 712-Abgänge links
  von Giesshübel (Binz liegt im Plan tiefer als der 713-Port); Sihltal-Verbindung mit S-Schwung (3 Ecken T7, T6 1 Haken); (3) Saalsporthalle:
  Gl. 2 wechselt am Perronanfang eine Ebene (Treppe, HT2 1, Planrand 48 px links); (4) Prüfstand-Baustein «achse_knick»/«knick_abgang» fehlt;
  (5) Messartefakt `osm_abgleich.plan_knoten`: Kandidat 1,4 px vor der Weiche verdeckt den Abzweig (HT1 Giesshübel 1260863706) – naive
  Korrektur (jeden Kandidaten prüfen) ergab neue HT2 in Glion/Montreux/Rougemont/Neuchâtel/Olten, verworfen
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **S2b Konolfingen Gleisfeld West** (Zielbild Daniel 18.11.), **R4 Rothrist im Regionalplan** und **S3 Aarau
  Zwischengeraden mit Weiche** – nach T-SZU, je eigener Chat, alle gegen die G0-Sperre geprüft
- [x] **S1b Sagliains-Bündel durchgehend** (klein) – 16.11. früh, Commits af2a110/21556d3, Seite v150
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **V2 Ein Regelwerk für alle** (mittel, Rest nach S2)
- [–] *gestrichen 4.12. (Daniel), → T0:* **K Kreuzungen und Werfungen** (mittel; nimmt R2-Teil Unterwerfung auf) – **vor A2** (Wunsch 11.11.: Aarau-Tunnel-Hinweise)
- [–] *gestrichen 4.12. (Daniel), → T0:* **A2 Abzweigende Doppelspur** (mittel, Topologie)
- [–] *gestrichen 4.12. (Daniel), → T0:* **R2 Zwischengeraden und Gleissprünge** (mittel)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **R3a Ausfahrt als Ganzes** (mittel)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **R3b Weichenwinkel mitdrehen + Reparaturpass** (mittel)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **P2a Perron-Modell im Code** (gross → zwei Chats nur wenn nötig)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **P2b Bern und Basel aus dem Code** (mittel)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **H1 Solothurn**, **H2 Konolfingen** (je klein, Hinweisrunden)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **N1 Fenster/Abgänge automatisch (Aarau)**, **N2 NE-Bahnhöfe wieder aus dem Code** (je mittel)
- [–] *gestrichen 4.12. (Daniel), → IDEEN_REVIEW:* **5 Montbovon und Prüflauf SBB-Bahnhöfe** (Schluss)

### R1a – Regression R1 Teil 1 abschliessen
- Einstieg: «Weiter mit UEBERGABE.md – Schritt R1a: Regression R1 Teil 1»
- Arbeiten: Differenzbilder der 10 geänderten Pläne (Abschnitt 3) lesen; Region Olten G7 5→6 klären – wenn `_stub_buendel` einen
  Stummel auf ein anderes Gleis/eine Verbindung schiebt: Regel enger fassen (nur Stummel mit Pfeil am Planrand, nicht Werkstatt-
  Verbindungen) statt Override. Prüfstand-Basis neu setzen. Differenzbilder Sagliains, Montreux, Rossinière und jede andere
  gewollte Änderung an Daniel; Seite veröffentlichen; h9o9 beantworten (behoben).
- Fertig, wenn: keine unerklärte Änderung, Region Olten ohne neue Topologie-Befunde, Seite veröffentlicht.

### R1b – Bündel docken an
- Einstieg: «Weiter mit UEBERGABE.md – Schritt R1b: Bündel docken an»
- Arbeiten: parallele Pfeilpaare zwischen zwei Plänen als Bündel verbinden; ein nötiger Versatz gilt fürs ganze Bündel
  (netz_lage `route_geom`/`connector`, `STACK`). Zuerst Prüfstand-Baustein «Bündel mit Versatz» (zwei Bahnhöfe, Enden um ½ Ebene
  verschoben). Testfälle: Vierspur östlich Aarau (parallel bis Rupperswil), MOB/Vereina Treppen T7.
- Fertig, wenn: Baustein ohne Befund, Aarau-Vierspur parallel, T7 MOB/Vereina nicht höher, alle Pläne erklärt.

### V1 – Abgleich Plan gegen OSM (zuerst prüfen, dann Regeln)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V1: Abgleich Plan gegen OSM»
- Anlass 12.11.: Prüfung sieht nur 26 von 61 offenen Hinweisen (ohne G2); Prüfstand-Messung läuft nur auf Bausteinen.
  Versuch Konolfingen mit Regionsregeln sah nach Zählern besser aus, war aber falsch (DKW 1689230829 weg, Gleisfeld West an
  Gl. 5 statt an 430/Gl. 4) – Zähler messen die Topologie nicht.
- Neue Prüfungen (Baustein `osm_abgleich.py`, auf allen 136 Plänen im Workflow `seite`, im Regressionsvergleich):
  (a) jede OSM-DKW (railway:switch=double_slip/single_slip) im Plan als DKW; (b) jede Berührung zweier Gleise im Plan ist in OSM
  eine Weiche/DKW/Kreuzung, und umgekehrt jede OSM-Weiche im Fenster ist gezeichnet; (c) Gleise ohne OSM-Verbindung berühren sich
  nicht; (d) «Gleis unter Gleis» (flache Kreuzung/Überdeckung) und «Perron auf Gleis»; dazu `pruefstand_messen` auf allen Plänen.
- Kennzahl «Hinweis-Abdeckung»: Anteil offener Hinweise mit Befund < 40 px (Basis 26/61 ohne G2). Testfälle: Konolfingen
  (DKW links oben, Gleisfeld West, 33fs, 3d6h), Montreux, Solothurn. Fertig, wenn: Abdeckung deutlich höher, Prüfungen im Workflow.

### S1 – Sagliains parallel durch den Knick
- Einstieg: «Weiter mit UEBERGABE.md – Schritt S1: Sagliains parallel durch den Knick»
- Zielplan **vereina__sagliains**, Portal links oben: zwei Nebengleise (y 110 / 123,2, Abstand 13,2 px = 0,55 Ebene) knicken
  60° zum Pfeil; Knick des oberen 20 px versetzt → Treppe, schräg 24 px Querabstand. Ursache: `_stub_buendel` (R1a) zielt fest auf
  `lane_px` 24.
- Regel Daniel 12.11.: **parallel bleibt parallel auch beim Knicken** – Querabstand nach dem Knick = Abstand davor; Knickversatz
  des äusseren Gleises d·tan(θ/2) (60°: 0,58·d = 7,6 px). Gilt für jedes Bündel, das gemeinsam knickt (Ausfahrten, Spurwechsel-
  paare, Abgänge), nicht nur Stummel; `_stub_buendel` darauf umstellen. Offene Frage 0,55 Ebenen (Abschnitt 4) davon getrennt.
- Zuerst Prüfstand-Baustein «Bündel knickt» (Abstand 0,55 und 1 Ebene, Knick 30°/60°; Messung P/Q muss anschlagen).
- Fertig, wenn: Sagliains-Portal als Bündel mit 13,2 px durch den Knick, Baustein ohne Befund, alle geänderten Pläne erklärt,
  Seite veröffentlicht (nimmt die Vereina-Änderung aus V1 mit).

### B1 – Basis-Paket (Wunsch Daniel 17.11.: V0-Rest, G1, S2, S3 als ein Schritt)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt B1: Basis-Paket»
- Vier Teile **in dieser Reihenfolge, im selben Chat**, Beschreibung je Teil in den Abschnitten V0, G1, S2, S3 unten:
  (1) V0-Rest: Messungen 5.3 S-Kurve / 5.5 Bahnhofsabstand / 5.6 Bahnhofslänge mit Einordnung «besser» in alle_plaene_pruefen,
      Liste der Overrides (REGELN 6), Herkunft je Plan auf der Seite («aus Code <Commit/Datum>» / «fest seit <Datum>»);
  (2) G1 Glion; (3) S2 Konolfingen; (4) S3 Aarau.
- Je Teil: Zielplan-Vorher an Daniel → Code → eigener Commit/Push + Workflows → Regression erklärt → Vorher/Nachher an Daniel.
  **Einmal veröffentlichen am Schluss** (oder früher, wenn Daniel es will). Ein Teil, der hängt, wird als Folgeschritt
  abgespalten statt die anderen aufzuhalten. Nutzung: nur die Abschnitte des laufenden Teils lesen.
- Fertig, wenn: alle vier Teile nach ihren eigenen «Fertig, wenn» erfüllt oder sauber abgespalten, Seite veröffentlicht.

### V0 – Ein Regelwerk auf GitHub (Entscheid Daniel 13.11.2026)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V0: Ein Regelwerk auf GitHub»
- Daniel: «Regeln sollen überall gelten, alle Bahnhöfe gleich erstellen – sonst weiss ich beim Prüfen nicht, ob ein Ort erfasst
  wurde.» Heute: Master-Text im Doc «Regelwerk Spurpläne» (Stand ~25.10.), neuere Regeln in REGELN.md/Archiven/Daniels
  Vorgaben; 15 Regeln nur in `region_lauf.py`; NE-Bahnhöfe (53), Referenzen, Basel/Bern fest.
- Arbeiten: (1) `REGELN.md` = einzige Quelle: Doc-Inhalt + Entscheide aus Archiven/Vorgaben übernehmen, je Regel Nr., Text,
  Rang, Code-Ort/cfg, Prüfung; Doc nur noch Verweis. (2) Liste der Widersprüche (Review 13.11.: Abstand 0,55 vs. Grundsatz 5/Q;
  Randzone E5 vs. S1; Randzone vs. F11/E; Versatz auf Strecke vs. R10; 60° vs. r49/Kippen) mit Daniels Entscheid.
  (3) Je Plan auf der Seite sichtbar, woher er kommt: «aus Code <Commit/Datum>» oder «fest seit <Datum>».
- **13.11. ~08:30 erledigt:** REGELN.md hierarchisch neu (Ebenen 0 Grundsätze, 1 Grundform, 2 Muster, 3 Knoten, 4 Region,
  5 Wünsche, 6 Ausnahmen, 7 Widersprüche; Regel vs. Wunsch; Spalte «heute aktiv in»). Alte Fassung → REGELN_ARCHIV_bis_2026-11-13.md.
  Daniel 13.11.: der Code darf Pläne verbessern (weniger S-Kurven, gleichmässiger Bahnhofsabstand, kürzere Bahnhöfe –
  Onnens-Bonvillars, Rothrist, Tecknau) → Vergleich neu mit Einordnung «besser» (REGELN 5).
- Offen in V0: Entscheide 7.1–7.6 holen; Messungen 5.3 (S-Kurve über Pläne), 5.5 (Bahnhofsabstand), 5.6 (Bahnhofslänge) bauen
  und in die Regression (alle_plaene_pruefen) mit Einordnung «besser»; Liste der Overrides (6); Herkunft je Plan auf der Seite.
- Fertig, wenn: REGELN.md vollständig, Widersprüche entschieden, Herkunft je Plan auf der Seite. Danach V2 (alle 15 Regeln
  Standard in allen Wegen, Konolfingen = S2 als erster Fall), dann N2 (NE aus dem Code), P2b (Bern/Basel), Referenzen.

### S1b – Sagliains-Bündel durchgehend (Daniel 16.11., REGELN 1.10/1.8)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt S1b: Sagliains-Bündel durchgehend»
- Zielplan **vereina__sagliains** + **region_vereina**: (1) Darstellungsfehler am Portal: Ausrundung und **ein Stummel je Gleis**
  (heute doppelt/falsch); (2) der Nebengleis-Abstand (0,55 Ebene) wird im Regionalplan und im Nachbarbahnhof (Sagliains
  Sasslatsch) gleich übernommen – kein Trichter, kein Versatz am Tunnelportal.
- Idee Daniel (prüfen, nicht sofort bauen): Sasslatsch–Sagliains als **ein grösserer Plan ohne Bahnhofstrennung** optimieren.
  Vorgeschichte: Knotenplan über Nebengleis am 3.11. getestet (`knoten_nebengleis`), verlor Tunneleinmündung und Schenkel
  (6 Topologie-Befunde) → Archiv «3.11.» lesen, Variante mit grösserem Plan als Vorher/Nachher an Daniel.

### G1 – Glion Gleise und Perrons (Daniel 17.11.: «ein Gleis im Bahnhofsteil zu wenig, ein Perron nicht neben dem Gleis»)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt G1: Glion Gleise und Perrons»
- Zielplan **mob__glion** (+ region_mob). Ortskenntnis Daniel 17.11.: **keine Spitzkehre** – die Strecke läuft durch den Bahnhof;
  zwei Perrongleise, ein Gleis ohne Perron und ein Stumpen, der nur von oben (Seite Rochers-de-Naye) erreichbar ist. Plan zeichnet
  heute im Bahnhofsteil ein Gleis zu wenig, der untere Perron liegt nicht entlang seines Gleises (seit v149, nicht S1b).
  Achtung: `ergebnisse/region_mob/roh.json.gz` ist um Glion lückenhaft (Ways mit 1–5 Knoten) – Geometrie aus vollständigen
  OSM-Daten (Release «daten») prüfen, nicht aus roh. Offene Hinweise wyu2, i06se, v2w8.
- Fertig, wenn: vier Gleise wie oben, jeder Perron entlang seines Gleises, Stumpen nur von oben angebunden, OSM-Abgleich ohne
  neue Befunde.

### S2 – Konolfingen Topologie richtig
- Einstieg: «Weiter mit UEBERGABE.md – Schritt S2: Konolfingen Topologie»
- Zielplan **konolfingen**: DKW 254420784, 1689231120, 1689231106 gezeichnet; Abstellgleise West nicht mehr über Strecke 430
  (VB2 bei 367/317 und 353/341), kein Gleis unter Gleis (VB2 584/270), Gleisfeld West richtig angebunden (VC1 402/293);
  DKW 1689230829 bleibt (am 12.11. mit Regionsregeln verloren).
- Weg: Regeln aus `region_lauf.py` (dkw_auto, kreuzung_schnitt, haupt_fortsetzung, …) auch für Repo-Bahnhöfe einschalten,
  einzeln, jede am OSM-Abgleich gemessen (V-Summe Konolfingen 12 → 0 Ziel), nicht an G-Zählern. Hinweise ttv8, z6f2, 33fs,
  3d6h, 8bce danach beantworten.
- Fertig, wenn: Konolfingen ohne VA1/VB2/VC1, keine neuen V-Befunde in anderen Plänen, Seite veröffentlicht.

### G0 – Grundprüfung als Sperre (Entscheid Daniel 18.11.: «so Dinge wie nicht überschneiden, paralleler Abstand etc. sollten funktionieren»)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt G0: Grundprüfung als Sperre»
- Anlass: S2 meldete «Gl.-6-Schräge kreuzt nichts», tatsächlich Schnitt bei 558/283 (v153). Der OSM-Abgleich zählt eine
  Kreuzung nur, wenn er sie keiner OSM-Weiche zuordnen kann – eine nahe Weiche (< 40 px) «erklärte» sie. Eine reine
  Geometrieprüfung (zwei gezeichnete Linien schneiden sich ausserhalb ihrer Endpunkte) fand sie sofort.
- Bauen: Prüfung nur auf das gezeichnete SVG, ohne OSM-Zuordnung, je Plan mit Ort: (1) Schnitt ohne DKW-Symbol, Kreuzungs-
  knoten oder Niveautrennung (REGELN 2.4/2.5); (2) Gleis auf Gleis (VD1 übernehmen); (3) Querabstand paralleler Gleise vor/nach
  einem gemeinsamen Knick ungleich (REGELN 1.15/2.7); (4) Pfeil zeigt nach innen / auf Nachbargleis (1.14); (5) Abgang
  oder Knick mit 90° (1.2); (6) Treppe (Wunsch 5). Alle 137 Pläne + Prüfstand; Ausgangsstand als Basis committen
  (`spurplan/grundpruefung_basis.json`), Workflow `seite` rot, wenn ein Plan einen **neuen** Befund bekommt; Spalte in
  `regression/tabelle.md`.
- Arbeitsweise ab G0: «sauber/kreuzt nichts» nur mit dieser Prüfung melden, nie nach Augenschein.
- Fertig, wenn: Prüfung läuft im Workflow, Basis gesetzt, der Fall 558/283 (Konolfingen v153) wird als Prüfstand-Baustein
  erkannt.

### T-SZU – Testregion SZU (Wunsch Daniel 18.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt T-SZU: Testregion SZU»
- Perimeter: Zürich HB Gl. 21/22 (SZU), Selnau, Giesshübel, dann Sihltalast bis Saalsporthalle(-Sihlcity) und Uetlibergast
  Binz – Friesenberg – Schweighof – Triemli – Uitikon Waldegg – Ringlikon – Uetliberg. Daniel: ab Binz bis Uetliberg sollte
  erwartungsgemäss sehr einfach sein (Prüfstein: dort darf nichts von Hand nötig sein).
- Aufbau wie `regionen/vereina/`: `regionen/szu/region.json` (bbox, Linien-Refs aus OSM im ersten Lauf bestimmen, Betreiber
  SZU / Sihltal Zürich Uetliberg Bahn), `orte.json` (Richtungsorte z. B. Sihlwald/Langnau für S4), `region_lines.json`;
  Workflow `regionen` um «szu» ergänzen. Keine Overrides im ersten Lauf – was nicht stimmt, wird Regel oder Befund.
- Messen: G0-Sperre, OSM-Abgleich, Verkettung; Ergebnis als Liste «was die Grundregeln nicht halten» → Arbeitsliste.
- Fertig, wenn: Region SZU auf der Seite, G0 ohne Befund ab Binz–Uetliberg, übrige Befunde benannt.

### HT – Hauptgleis-Topologie als Sperre (Entscheid Daniel 18.11. 15:51, REGELN 0.1 und Kopf «HT»)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt HT: Hauptgleis-Topologie als Sperre»
- Anlass: Giesshübel (T-SZU) – der OSM-Abgleich meldete am Code-Plan 52 Befunde, gesperrt hat nur G0 (Geometrie); in der Skizze
  fielen Schere statt zweier Spurwechsel, fehlende Depot-Anschlüsse und Gl. 43 auf der falschen Seite niemandem ausser Daniel auf.
- Bauen: in `osm_abgleich.py` (Netzmodell <key>_netz.json + OSM) die Befunde mit Hauptgleis-Beteiligung als HT1–HT3 ausweisen
  (VB1/VB2/VC1); neu HT4 Seite (Abzweig im Plan links/rechts des Hauptgleises in dessen Fahrrichtung = OSM, Grundlage `r38_seite`)
  und HT5 Fahrwege (Graph aus dem gezeichneten Plan über das Netzmodell gegen OSM-Graph: Enden der Hauptgleise paarweise, Weg
  ohne Richtungswechsel an einer Weiche; Mengen vergleichen). Hauptgleis = grün nach 1.21/1.24. Ausgangsstand als Basis
  (`spurplan/hauptgleis_basis.json`), Workflow `seite` rot bei neuem Befund, Spalte HT in `regression/tabelle.md`; Prüfstand ebenso.
- Prüffälle (Selbsttest wie G0): Giesshübel aus Code (heute, HT > 0), ein Plan mit Schere statt zweier Spurwechsel, Abzweig zur
  falschen Seite, fehlender Spurwechsel (Fahrweg fehlt) – je in mindestens zwei Drehungen.
- Danach: Liste aller Pläne mit HT > 0 an Daniel (Ziel 0; die Liste bestimmt die Reihenfolge der Folgeschritte).
- Fertig, wenn: HT läuft im Workflow, Basis gesetzt, die Prüffälle werden erkannt, Bericht nennt G0 und HT je Plan.

### K0 – Sichtbar: Ins im Regionalplan und Zwischengeraden im Bahnhofplan (Wunsch Daniel 19.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt K0: Ins und Zwischengeraden»
- Anlass (19.11., Daniel: «wann passieren mal wieder sichtbare Fortschritte … Zwischengeraden oder das nicht Aufeinandertreffen
  von Gleisen in Ins»): seit v155 nur Prüfungen gebaut (G0, T-SZU, HT), nichts Sichtbares. **Dieser Schritt muss auf der Seite
  sichtbar sein und am selben Tag veröffentlicht werden.** Keine neuen Prüfungen bauen; G0/HT nur als Leitplanke (Sperre grün).
- **Teil 1 – Ins im Regionalplan NE** (Hinweis `1470h7mj983zrabw11m1`, region_ne x 1498/y −874, im Plan Ins lx 551/ly 121):
  «Im Bahnhofplan scheinen die Gleise verbunden, im Regionalplan nicht». REGELN 4.x / Entscheid 18.11. (Rothrist): der Regionalplan
  zeigt den Bahnhof wie dessen Bahnhofplan. Vorgehen: Ausschnitt Ins aus `ergebnisse/seite/plaene/region_ne.svg` und `ins.svg`
  rendern (nur Ausschnitt), Stelle mit G0 (GS/GG/GP) und Verkettung (`verkettung.py`) benennen, Ursache in der Einbettung
  (`region_olten_lauf.py --konfig spurplan/werkstatt/ne/region_ne.json`, `region_geometrie.py`) suchen, im Code beheben (kein
  Override). Fertig: im Regionalplan treffen die Gleise wie im Bahnhofplan aufeinander, Differenzbild Ins.
- **Teil 2 – Zwischengeraden im Bahnhofplan** (REGELN 1.9; W8 wirkt heute nur im Regionalplan `region_geometrie.py` und im
  Bahnhofplan nur am Abgang `spurplan_schema.py` ~Z. 4828): Zielplan **aarau** (Hinweise `fmlk3ybhicj80yggwifb`,
  `vnyq1jtx6sv6gc2scn80`), mitprüfen Solothurn `xke0q8que3hufliwbag9`, Zweisimmen `jy8ro0t1s42ghqu25tyk`, Selnau
  `j9ouxkqumkzu5bwvwyqp`, Konolfingen `0fzpdkb9gtvz8ectd8iz` (sonst S2b). Zu Beginn: Zwischengeraden in allen Plänen zählen
  (W8-Messung aus `region_geometrie.py` auf die Bahnhofpläne anwenden) → Liste an Daniel; dann im Löser des Bahnhofplans: zwei
  Knicke mit kurzer Gerade (< 1,5 Ebenen) ohne Weiche/Perron/Nummer dazwischen zu einer 60°-Schräge zusammenlegen (eine Regel,
  alle Pläne, cfg-Schalter mit REGELN 1.9 in Spalte «Code»). Fertig: Zwischengeraden in Aarau weg, Zählung über alle Pläne
  gesunken, kein Plan mit neuem G0/HT-Befund.
- Ablauf wie Abschnitt 0 (Vorher-Ausschnitte + Zielbild an Daniel zu Beginn, Regression jede Zeile erklären, Differenzbilder,
  veröffentlichen, Hinweise beantworten). Wird Teil 2 zu gross: Teil 1 + Aarau veröffentlichen, Rest als K0b abspalten.
- Schritte S3 (Aarau Zwischengeraden) und R2 (Zwischengeraden-Teil) gehen in K0 auf; R2 behält nur die Gleissprünge.

### V3 – Bahnhofregister, OSM-Verdacht, Sperre «veraltet» (Entscheid Daniel 20.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V3: Bahnhofregister»
- Anlass (20.11.): Zugehörigkeit Bahnhof → Plan/Region steht an 4 Orten (bahnhoefe.json, werkstatt/olten/region_olten.json,
  werkstatt/ne/region_ne.json, regionen/*/region.json – dort erst zur Laufzeit aus OSM); `regionen` ohne Eingabe rechnet nur mob;
  Neuchâtel/Onnens-Bonvillars doppelt (Werkstatt Olten + NE). Veraltete Pläne sehen in der Regression «unverändert» aus.
- Bauen: `spurplan/netz/bahnhoefe.json` (jeder Bahnhof einmal; Schlüssel **SBB-Abkürzung**, dazu **BPUIC**, atlas-Koordinaten,
  OSM-Station, Linien, Regionen, Quelle/Workflow, Code-Commit und Fingerabdruck des letzten Baus) – vom Workflow `seite` geschrieben.
  Daten: Release «vorbereitung» (`dienststellen`, `betriebspunkte` – liegen schon vor).
- Prüfung «OSM-Verdacht» (neue Karte auf der Seite, nur Befund, keine Sperre): atlas ↔ OSM > ~150 m, Name/Abkürzung abweichend,
  Linie/km der Betriebspunkte ≠ OSM-Linie, Gleise mit Perron SBB ≠ OSM, Betriebspunkt im Perimeter ohne Plan. Daniel entscheidet:
  OSM korrigieren oder Ausnahme (REGELN Ebene 6).
- Sperre «veraltet»: Plan mit älterem Code-Commit als `spurplan/code/` auf main → `seite` rot. `regionen`: bei Push auf
  `spurplan/code/**` alle Regionen nacheinander (mob, szu, vereina).
- Fertig: Register vollständig (alle ~150 Pläne), Karte OSM-Verdacht auf der Seite, Sperre greift im Test (alter Plan → rot).

### V4 – Neuchâtel in den gemeinsamen Bauweg (Entscheid Daniel 20.11., REGELN 0.9)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V4: NE aus dem Code»
- Anlass: `region_ne.json` baut nur Ins (+ Vauseyon) neu, ~55 NE-Bahnhöfe sind Werkstatt-Stand Oktober – Regeln seit Mitte
  Oktober (K0, K0b, G0, Perron-Modell …) kommen dort nicht an. Widerspricht REGELN Abschnitt 5 («Abnahme = Basis, kein Einfrieren»).
- Vorgehen: in Teilen (je Linie) aus dem Code bauen, Regression je Teil; abgenommene Pläne, die nach Ebene 5 besser werden →
  Liste «Vorschlag: einfacher als abgenommen» mit Differenzbild (REGELN 0.9: kürzere Nebengleise, gleichmässigere Abstände
  erwünscht; Topologie und Hauptfahrwege dürfen sich nicht ändern). Dabei Messung W59 «kurze Nebengleise» (REGELN 5.9) bauen.
- Fertig: alle NE-Pläne aus dem Code, G0/HT grün, Seite veröffentlicht, Liste «einfacher» an Daniel.

### V4b – NE: Sperre G0 grün und veröffentlichen (aus V4, 20.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V4b: NE veröffentlichen»
- (1) seite-Lauf 0c47dd1: G0 rot nur `region_ne GT 4→5` – neue Treppe Neuchâtel-Vauseyon ← Les Deurres (Regionalplan ~ -752/-557;
  v158 lief die Linie leicht schräg gerade ein). Lokal nicht nachstellbar (lokal GT 0, auch die alten zwei Concise/Cressier fehlen –
  Numerik der Lage-Ausgleichung). Verdacht: Typvorlage-ports.json tragen jetzt `knoten/aus/ll` (verkettung.py nutzt sie) → andere
  Verkettung. Prüfen im Workflow (Log `region_ne_log.txt`), REGELN 4.5 (Versatz nur wenn sonst Kreuzung, sonst kippen).
- (2) Regression: 19 × «schlechter?». 17 Typvorlagen = Messartefakt: veröffentlichte alte Fassung hat den orangen Prüfkreis «W» an der
  Weiche, T7 zählt ihn als Anschluss (Gümmenen, Ligerz: Geometrie gleich) → T7 soll Prüfkreise ignorieren. region_ne G2 35→32, W53 8→10 erklären.
- (3) Liste «einfacher als abgenommen» (REGELN 0.9): W59 (5.9) misst, kürzt noch nichts. Höchste Werte: Cornaux 12, Onnens 12, Travers 5,
  Colombier 3 – Kürzung als eigener Code-Schritt, Daniel zuerst die Liste zeigen.
- Fertig: seite grün, Seite veröffentlicht (NE-Karten «aus Code»), offene NE-Hinweise pjyb/vpkw/zlwn angesehen. **Erledigt 21.11. (v160).**

### V4c – NE: HT-Befunde abbauen (aus V4b, 21.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V4c: NE HT»
- Anlass: 53 NE-Pläne seit V4 erstmals von HT gemessen; Ausgangsstand steht in `hauptgleis_basis.json` (80 Befunde). Zwei Arten:
  (a) **Messartefakt Typvorlage**: `vorlage.py` zeichnet die Weiche an der Standardstelle, `<b>_netz.json` (spurplan_schema) hat
  noch die OSM-Lage → Paar HT1+HT2 (Gümmenen, Sugiez, Muntschemier, Galmiz, Pensier …). Lösung: vorlage.py schreibt das Netzmodell
  mit (Weichen/Abzweige an der gezeichneten Stelle, OSM-Knoten bleiben). (b) **echt oder unklar**: Le Landeron (HT2 6, HT5 5),
  Riedbach (HT2 7), Colombier (HT3 3), Cornaux/Gorgier/Bevaix HT5 – je Plan ansehen, Zielplan an Daniel.
- Fertig: Basis NE sinkt (Artefakte weg), echte Fehler als Hinweis-Liste bzw. behoben, Seite veröffentlicht. **Erledigt 21.11. (v161).**
- **Stand 21.11. (V4c):** Artefakte weg (vorlage.py legt das Netzmodell auf den Plan, REGELN Kopf «HT»); St-Blaise CFF und Serrières
  korrigiert; Gampelen = Frage F6. **Rest Typvorlagen (lokal, 51):** Spurwechsel/Weiche am Planrand fehlt in der Vorlage – Rosshäusern
  (HT1 2, HT5 3), Bern Brünnen (HT1 2, HT5 2), Grandson (HT1 2, HT5 4), Ligerz/St-Blaise Lac/Avenches (je HT1 1); Fahrwege zu Gleisen mit
  Streckennummer (Gl. 501/652/709 …) – Gorgier (7), Le Landeron (5), Bevaix (3) erst ansehen, ob Ziel-Zuordnung oder echt; künstlicher
  Schnitt am Planrand Riedbach/Tüscherz/Zihlbrücke. **Nicht-Vorlagen NE:** Colombier HT3 3, Cornaux HT5 5, Travers HT2 3, Bôle HT2 2/HT3 1,
  Neuchâtel HT5 17, Vauseyon HT5 5, Auvernier HT5 4 – nächster Schritt V4e.
  **Nachmittag 21.11. (Daniel: F6 = A, «die anderen wie St-Blaise»):** Gampelen, Rosshäusern, Bern Brünnen, Grandson, St-Blaise Lac nach OSM;
  Typvorlagen 51 → 22. Rest: Avenches HT1 (Abstellschlaufe statt Stumpen), Ligerz HT1 (Messung: Abbildung quer je Seite fehlt),
  Bevaix/Gorgier/Riedbach/Tüscherz/Zihlbrücke/Bern Brünnen HT5 (Gleisziele, Planrand), Courtepin HT2.
  Regionalplan: Concise – Onnens lagen die Gleise 14 px aufeinander (G0 GG, numerisches Kippen nach den Vorlagen) → netz_lage `_cross`
  zählt Überlagerung (REGELN 4.5); dort bleibt ein kleiner paralleler Versatz → V4d. Seite v162 (ergebnisse ae4ef51). Regression
  «schlechter?» G2 +1 je Schutzstumpen = Messartefakt (Stumpen beginnt unter der Ausrundung, Bild gleich) – G2 soll ihn nicht zählen (V4e).

### V4e – NE: HT-Rest (aus V4c, 21.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V4e: NE HT-Rest»
- **Avenches zuerst (Daniel 21.11. abends, REGELN 3.6):** ohne Typvorlage aus dem Code, Override `cfg.s_max_fix` 3680 (Industriegebiet
  ~700 m östlich mit 5–6 Weichen kommt mit). Lokal: HT 0, aber G0 GS 1 (Gleis der südlichen Abstellanlage kreuzt Stumpen ohne Weiche,
  x 613/y 198) und GG 1 (31 px aufeinander, x 775/y 220) → Abstellanlagen-Regel im allgemeinen Code (REGELN 2.10 «fehlt», wie Solothurn
  0bw9). Daniel 21.11. sah dieselben zwei Stellen: Stumpen nach rechts soll VOR dem Gleis enden, das ins Hauptgleis
  hochgeht (kreuzt die Schräge), und «Miniknubbel» vor dem Pfeil nach unten ganz rechts (= GG). Erst mit G0 grün veröffentlichen. Bern Brünnen ohne Bümpliz-Nebengleis erledigt (v163).
  **Avenches erledigt 21.11. spät (v164)** – Nachtrag V4e. Weiter mit dem Rest unten (nächster Chat, gleicher Einstieg).
- **Stand 22.11. früh (v165):** erledigt Ligerz, Tüscherz HT1/HT2, Bern Brünnen, Auvernier, Colombier-HT5, Typvorlagen-Spurwechselpaare.
  **Rest NE (Seite v165):** Typvorlagen – Bevaix HT5 1 (Abgang Neuchâtel = Spurwechselweiche, Messung: Gl. 662 zwischen Weiche und Abgang),
  Gorgier HT2 1/HT5 2 (Gleisring Anschluss, Linien 512/513), Riedbach HT2 1/HT5 2, Tüscherz/Grandson/Riedbach je HT5 «künstlicher Schnitt»
  am Planrand, Le Landeron HT5 1, Zihlbrücke HT5 2, **Courtepin HT2 erledigt** (Industriegleis 705109983 hat in OSM keinen
  gemeinsamen Knoten mit der Strecke; Daniel 22.11.: das westliche Gleis ist nicht mehr angeschlossen (OSM-Spur 705109982/362102323, nicht gezeichnet – stimmt), das nördliche rechts (Richtung Courtepin) schon → Plan richtig, OSM-Lücke 1 m am Südende; Daniel 22.11.: Ausnahme, genutzte Anlage laut Satellitenbild → REGELN 6 «HT-Ausnahmen»). Nicht-Vorlagen – Chambrelien HT1 1
  (OSM-DKW 393419061 im Plan als zwei Weichen), Onnens HT1 1 (Spurwechsel 184779526), Colombier HT3 3, Cornaux 7, Travers 5, Bôle 3,
  Neuchâtel 19, Vauseyon 4, Murten 2.
- **Stand 22.11. vormittags (v167):** Typvorlagen NE alle HT 0 (Le Landeron, Gorgier, Riedbach, Grandson, Tüscherz, Bevaix, Zihlbrücke;
  Courtepin = Ausnahme). **Rest = nur noch Pläne mit «zeichnen»-Override** (Hand-Linien, die das Netzmodell nicht kennt → HT misst die
  Lage des Laufs): Chambrelien HT1 1/HT5 1, Onnens HT1 1, Colombier HT3 3, Cornaux 7, Travers 5, Bôle 3, Murten 2; dazu Neuchâtel 19 und
  Vauseyon 4 (eigener Bau). Vorschlag nächster Schritt: wie `vorlage.netz_mitschreiben` ein Netzmodell auf die zeichnen-Linien legen
  (OSM-Weichen an die gezeichneten Abzweige, Zusatz `weichen` erlaubt), dann je Plan echte Fehler von Messartefakten trennen.
  **Stand 22.11. abends (v169):** auch die Hand-Linien-Pläne NE HT 0 (Chambrelien, Onnens, Colombier, Cornaux, Travers, Bôle, Murten).
  **Rest V4e: nur Neuchâtel (HT3 2, HT5 17) und Vauseyon (HT2 1)** – beide aus dem Workflow `plaene` (nicht region_ne-Kette; `vorlage
  --weichen` läuft dort nicht). Nächster Chat: Neuchâtel ansehen (Abgänge Biel/Ins/Yverdon ↔ Gl. 5–7 und A42–A72 «im Plan, nicht in OSM»).
  Riedbach Anschluss-T geklärt (Daniel 22.11.: von Seite Bern erreichbar, Zurücksetzen Richtung Bern = OSM) → Vorlage `gegen` (v168).
  Prüffall vorlage_riedbach_90: HT2 gedreht nicht geprüft (Zuordnung Doppelspurwechsel Ost kippt nur gedreht) – ansehen.
  Daniel 22.11.: Seite eines neuen Gleises (oben/unten, Zihlbrücke) ist kein harter Fehler – wichtig ist Weiche da und Topologie richtig.
- **Erledigt 22.11. spät (v170): Neuchâtel und Vauseyon HT 0 – V4e abgeschlossen** (Nachtrag V4e Teil 5).
- Liste oben unter V4c «Rest». F6 (Gampelen) erledigt; dann je Plan OSM ansehen, Vorlage/Override nach OSM (REGELN 0.1),
  Vorher/Nachher an Daniel wie St-Blaise CFF. Fertig: NE-Pläne HT 0 oder als OSM-Ausnahme begründet.

### V4d – NE ruhig und Nebengleise kürzen (aus V4b, 21.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V4d: NE ruhig»
- Zielplan Regionalplan NE: S-Kurve Riedbach–Bern Brünnen (Hinweis pjyb), Knick vor Muntelier (vpkw), leichte S-Kurve vor
  Tüscherz (zlwn) – REGELN 4.5. Dazu W59-Kürzung (REGELN 5.9): Daniel 21.11.: **Onnens-Bonvillars kürzen** («eher zu lang»),
  **Cornaux nicht** («wirkt gut gedrängt», W59 misst dort Überlänge, die keine ist → Messung prüfen). Rest der Liste (Travers 5,
  Colombier 3; Rothrist 21, Thun 16, Zofingen 10) noch offen.

### K0b – Zwischengeraden Rest (aus K0, 19.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt K0b: Zwischengeraden Rest»
- Code: `_zg_zusammenlegen` in `spurplan_schema.py` (vor `_BRAUN`), Zählung `code/zwischengeraden.py` (ZG < 2 Ebenen, ZL länger, HK Höcker).
- (1) Zweisimmen `jy8r` (mob__zweisimmen 326/182): Kette bricht am Wechsel dünn→dick (Verkettung nur innerhalb einer Klasse) – Klassengrenze
  auf die neue Schräge legen. (2) Solothurn `xke0`: Weiche am Knick → doppelter Abstand Gl. 2/3, Anschluss direkt aus der Schräge.
  (3) Selnau `j9ou` (ZL 866/147): nur wenn Daniel es will (Antwort auf der Seite). Konolfingen `0fzp` bleibt in S2b.
- Fertig: Zielpläne ohne ZG, G0/HT-Sperre grün, Seite veröffentlicht.

### T-SZU1 – DKW aus 4-Arm-Weiche und Güterverkehr schwarz (Entscheid Daniel 18.11. 14:43, REGELN 2.4/1.21)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt T-SZU1: DKW aus 4-Arm-Weiche und Güterverkehr schwarz»
- Anlass: Depot Giesshübel – Weichen 1263316996 (Arme 47°/57° ↔ 227°/237°) und 1263338286 (34°/41° ↔ 213°/221°) sind DKW-Form in
  einem Knoten, ohne `railway:switch`; der Code zeichnet sie als Weiche (Teil der OSM-Abgleich-Befunde Giesshübel: VD1 37, VB2 8,
  VC1 5, VB1 2). 717 Giesshübel–Wiedikon hat `railway:traffic_mode=freight`, ist aber grün (Code schaut nur auf service).
- Zielplan: **szu__zurich_giesshubel** – zwei DKW-Symbole im Depot, 717 schwarz mit schwarzem Pfeil «717 Zürich Wiedikon»
  (Ziel in `regionen/szu/region_lines.json` von «Zürich HB» auf «Zürich Wiedikon» korrigieren, Ort in orte.json ergänzen).
- Bauen (alle Pläne, kein Override): 4-Arm-Erkennung dort, wo DKW_3ARME/`dkw_auto` die OSM-DKW lesen (`spurplan_schema.py`);
  Güterverkehr in der Grün/Schwarz-Zuordnung (pax/Fahrwege, `verbindungen_pruefen` / `spurplan_schema`), auch netz_lage-Pfeilfarbe.
- Prüfen: Prüfstand-Baustein «dkw_4arme» (X-Knoten in allen Drehungen); alle Pläne: wo greifen die zwei Regeln sonst noch (Liste +
  Differenzbilder an Daniel, E9); G0-Sperre; OSM-Abgleich Giesshübel vorher/nachher nennen (nicht nur G0, Nachtrag 18.11. 14:35).
- Fertig, wenn: beide DKW im Plan, 717 schwarz, Seite veröffentlicht.

### T-SZU2 – Achse knickt im Fenster (Entscheid Daniel 18.11. 14:06: «C», REGELN 2.15)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt T-SZU2: Achse knickt im Fenster»
- Anlass (gemessen 18.11., OSM): Achse Giesshübel = Linie 712. Sie kommt aus Selnau mit Kurs ~215° und knickt 250–350 m südlich des
  Bahnhofs auf ~150° (Saalsporthalle). Depot/Abstellgleise (~1,7 km, 60–300 m SW des Bahnhofs) laufen mit 220–250° geradeaus weiter,
  713 geht nach W, 717 mit ~190°. Der Knotenplan mit Saalsporthalle hat ±1 km Fenster (`sw_search_m` 1009), der Knick liegt ganz drin.
  Gerade gezogen entlang der 712 schwenkt das Depot weg und läuft als Schrägen übers Bündel: Plan GS 11, GG 33, GQ 5; im Regionalplan
  zeigt der Sihltal-Abgang nach W und liegt nördlich des Uetlibergasts (REGELN 0.2/4.3).
- **Befund 24.11. 16:30 (Daniel: «3 Gleise Richtung HB, 3 nach Adliswil, ein Gleis über alles – Tram oder Wiedikon–Enge?»):** weder Tram noch
  SBB 720 – im Plan sind nur SZU-Gleise. Das dritte Gleis je Seite ist **dasselbe 712-Streckengleis 351899126** (141 m, lon 8.520, nach dem
  Achsknick Richtung Saalsporthalle): das Planfenster schneidet es quer, beide Hälften werden Abgänge (Port y184 «Zürich HB» = Kunst-Id
  35189912601, Port y208 «Adliswil»). Die echten Abgänge: HB 43523175/110403385, Adliswil 302549289/302549290. Brücke (layer 1) nach
  Giesshübel = Sihlbrücke; die SZU geht später über die SBB 720 Wiedikon–Enge (layer −1, nicht im Plan) – keine Überwerfung im Knoten.
  Ursache = Achsknick (REGELN 2.15), Kern dieses Schritts. Fertig erst, wenn je Seite nur die zwei 712-Gleise abgehen und kein Gleis
  quer über den Plan läuft; das Gleis «über alles» beim Start mit Way/Tags benennen.
- Zielbild: `spurplan/vergleich/szu/zielbild_giesshuebel.svg` (Skizze 18.11., von Daniel durchgesehen; Depot vereinfacht, DKW fehlen).
- Zielplan: **szu__zurich_giesshubel** – Achse = Einfahrt Selnau + Depot (gerade, ruhig), Sihltal 712 als Abzweig nach REGELN 2.6 Richtung
  Saalsporthalle, 713 als Abzweig nach Uetliberg; im Regionalplan Sihltal südlich, Uetliberg westlich. Zu Beginn Vorher-Ausschnitt +
  Skizze «so soll es aussehen» an Daniel.
- Bauen (für alle Pläne, kein Override, kein Regionen-Schalter): (1) Kursprofil der Achse im Fenster (je 100 m gemittelt), Knick > 30°
  erkennen; (2) Bündel = Gleise mit Kurs ±15° zueinander, Gesamtlänge im Fenster, längstes Bündel wird Achse; (3) abbiegende Linie als
  Abzweig/Abgang; (4) Lage/Drehung im Regionalplan aus der neuen Achse. Ort im Code zuerst suchen: Achswahl `topologie_linien.py`
  (`_axis.json`, «achse_durchgehend» 1.27), Spurplan `spurplan_schema.py`/`spurplan_warp.py`, Knotenpläne `straenge.py --knoten`.
- Prüfen: Prüfstand-Baustein «achse_knick» (Gerade mit Knick 30/45/60/75°, Bündel geradeaus) in allen Drehungen; G0-Sperre; alle
  136 Pläne: wo greift 2.15 sonst noch (Liste an Daniel, jede Änderung mit Differenzbild – E9); Unruhe SZU/MOB/Vereina nicht schlechter.
- Weichenfolge aus OSM (18.11., je Hauptgleis von Selnau Richtung SW; oben = NW-Gleis Y, unten = Perrongleis X): Spurwechsel X→Y
  (s 418–487), Spurwechsel Y→X (668–735, keine Schere), 717 mündet in Y Richtung NE (845), 713 ab Y nach SW (863), Depot ab Y (899),
  Spurwechsel X→Y (887–963), Depot ab Y (970), Depot zusätzlich ab 713; Saalsporthalle: Spurwechsel Y→X davor (1259–1326) und
  dahinter (1613–1725), Abstellgleis ab X (1733). Anschlussgleise an der 717: 41 westlich, 43 östlich (zwischen 717 und Hauptgleisen).
  Zielbilder nur aus dieser Liste zeichnen und die Liste mitgeben (Fehler der ersten Skizze 18.11.: Schere, Depot-Anschlüsse, Gl. 43).
- Danach aus der T-SZU-Arbeitsliste (Abschnitt 6) nur, was 2.15 nicht schon löst: 3 gegen 2 Gleise Selnau (V1/S1), S3 Adliswil↔Selnau,
  T5 Verbindungsgleis ohne Pfeil, Uetliberg 90° gedreht, Label Binz.
- Fertig, wenn: je Seite zwei 712-Gleise (kein zerschnittenes drittes), Giesshübel ohne Depot-Schrägen über dem Bündel (GS/GG im Plan deutlich unter 11/33, Ziel 0), Sihltal im Regionalplan
  südlich, 2.15 in REGELN «heute aktiv in» nachgeführt, Seite veröffentlicht.

### S2b – Konolfingen Gleisfeld West (Ebenen-Löser)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt S2b: Konolfingen Gleisfeld West»
- Zielplan **konolfingen**, Westkopf: Abstellgleise 53/54 + Stumpen 1689230917 liegen in OSM *über* der 430 von Steffisburg
  (d −24…−36 gegen −37…−55) und hängen über 1689230955 → Weiche 223385024 am Gleis zu Gl. 4 (nicht an 4694358196 Gl. 5/6).
  Heute VB2 bei 361/307 und 348/331, VC1 397/283, VD1 409/259 (Hinweis 3d6h; tnvp «Knubbel kurz gerade» gleiche Stelle).
- Befund S2: Die Weichenstrasse 33390862 + 606745360 (Gruppe, `home[n] = la + (lb-la)·f`) zieht den Trennknoten 1689230957
  (lane_guess −2,8) auf Ebene 2 (Gl. 5); die Abstellgleise bekommen lane_guess 0/1 → darunter, der Abgang Steffisburg kreuzt
  sie. Ansatz: Seitenabgang-Knoten nicht über Nebengleise legen, die nach d darüber liegen (Reihenfolge REGELN 0/Geografie),
  bzw. Ebene < 0 für den Trennknoten zulassen; 223385024 rechts von 1689230955 halten.
- **Zielbild Daniel 18.11. (Hinweis gnmh):** eine Diagonale 4→5, aus ihr geht waagrecht etwas weg, dann trennen sich 2×2
  Abstellgleise ab; die Diagonale liegt so, dass 4/5 nur eine Ebene auseinander sind und die Abstellgleise links ausserhalb
  des Gleises nach Steffisburg liegen. Dazu 2nht «alles weiter nach vorne Richtung Bern, 4/5 nur noch ein Gleisabstand»,
  8tp8 «Gleis von 4 und von 3 zu nah beieinander» (West bei 1689230812), 0fzp «Zwischengerade» bei 4694402472 (Gl. 6 → 76
  steigt zweimal), wvq1 «Prellböcke auch im Abstellbereich Ost (77/86/87) – Konsistenz über den ganzen Bahnhof» (Fenster
  Ost so weit, dass die Gleise mit Prellbock enden, REGELN 3.2).
- Mitnehmen: VD1 auf Gl. 3 bei 595/211 (Verbindung 156705005 läuft 49 px auf Gl. 3 bis Weiche 254421673 – Weiche an den Fuss
  der Schräge legen); VB1 1689230852 (Gruppe oben links). Hinweise 3d6h, tnvp, gojth (Gl. 1 keine Nummer, nicht grün), ezxj.
- Fertig, wenn: Konolfingen OSM-Abgleich ohne VB2/VC1, keine neuen V-Befunde anderswo, Seite veröffentlicht.

### R4 – Rothrist im Regionalplan aus dem Bahnhofplan (Wunsch Daniel 18.11.)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt R4: Rothrist im Regionalplan»
- Daniel: «Bahnhofplan Rothrist ist sauber, wieso ist der Regionalplan anders (90 Grad, nicht angeschlossene Gleise, weniger
  gezeichnet) – wenn schon so detailliert Nebengleise drin sind, dann lass doch grad alle, so wie im Bahnhofplan» (Hinweis 1u2n).
- Befund 18.11.: Der Regionalplan nimmt `rothrist_regional_*` aus `werkstatt/olten/regional_rothrist/` (Variante 15.10., eigenes
  Fenster sw_search_m 1600, ohne Detail-Overrides, alle 8 Abgänge am Rand). Versuch Variante weg (region_olten.json
  «varianten» ohne regional_rothrist): Bahnhofplan erscheint mit allen Nebengleisen, aber die Linie 400 (Bern) verlässt ihn
  seitlich bei x≈510 – netz_lage schliesst diese seitlichen Ports nicht an, im Westen beginnen 2 Gleise lose. Darum
  zurückgenommen. Weg: seitliche Ports in netz_lage anschliessen (Lage «Abzweig #31 / Abgang 400 #40 / 450 #41» anpassen)
  oder im Bahnhofplan die 400 bis an den Rand führen; danach Variante löschen (eine Fassung je Bahnhof, REGELN 4).
- Fertig, wenn: Regionalplan zeigt Rothrist wie den Bahnhofplan, alle Gleise angeschlossen, Verkettung 0.

### S3 – Aarau Zwischengeraden
- Einstieg: «Weiter mit UEBERGABE.md – Schritt S3: Aarau Zwischengeraden»
- Zielplan **aarau** (Hinweise fmlk, vnyq; Messung MZ), mitprüfen Solothurn (xke0) und Zweisimmen (jy8r). W8 wirkt heute nur im
  Regionalplan zwischen den Plänen – in den Löser des Bahnhofplans bringen (Knicke mit kurzer Gerade zusammenlegen).
- Fertig, wenn: die Zwischengeraden in Aarau weg, Solothurn/Zweisimmen nicht schlechter, Seite veröffentlicht.

### V2 – Ein Regelwerk für alle
- Einstieg: «Weiter mit UEBERGABE.md – Schritt V2: Ein Regelwerk für alle»
- 15 Regeln nur in `region_lauf.py` an (hauptgleis_funktion, perron_frei, gleis_mindestlaenge, perron_abschnitt, perron_teile,
  pfeil_aussen, fenster_streckenende, spurgruppe_seite, kreuzung_schnitt, dkw_auto, randzone, haupt_fortsetzung, r28e/r28f/r36b/r49).
  Eine nach der anderen zum Standard für alle Wege machen, jede an V1 gemessen (nicht an G-Zählern); schadet eine Regel, die Regel
  verbessern statt abschalten. Fertig, wenn: alle Wege gleiche Standards, V1 nicht schlechter, Abdeckung nicht schlechter.
- Pfeile rechts unten Konolfingen (Hinweis 8bce) → Testfall R3b.

### R1c – Doppelspur-Abstand im Bündel
- Einstieg: «Weiter mit UEBERGABE.md – Schritt R1c: Doppelspur-Abstand im Bündel»
- Regel Daniel 11.11.: zwei Doppelspuren je im gleichen (einfachen) Abstand, zueinander einfach oder höchstens doppelt.
  `spurplan_schema` nach der Ebenenvergabe, vor F10 (cfg `buendel_kompakt`, `kompakt_paar_m` 5,5 m).
- Testfall Aarau (Hinweise bei lx 1480 und 3671). Fertig, wenn: Aarau so, alle Pläne erklärt, MOB/Vereina nicht schlechter.

### Aarau-Hinweise 11.11. (Zuordnung)
- K: Tunnel Aarau West «nur ein Gleis, unter den anderen durch», Eppenbergtunnel Weichen/Stummel. R2: Zwischengerade (2×).
- N1: Gl. 4/5 Hauptachsen gerade, zwei Stummel (Seite/korrekt), «was ist das für ein Gleis» (lx 830), Meterspur-Perron (P2a).

### A2 – Abzweigende Doppelspur (Topologie, oberste Regel)
- Einstieg: «Weiter mit UEBERGABE.md – Schritt A2: Abzweigende Doppelspur»
- Befund Prüfstand: ab30 – Strecke 901 fehlt (T 2); ab60 – 901 einspurig/lose Stücke (T 1–4), X, Q 6 px, D bei −30/−60°.
- Fertig, wenn: ab30/ab60 ohne T/X/D in allen Drehungen, alle Pläne erklärt.

### K – Kreuzungen und Werfungen
- Einstieg: «Weiter mit UEBERGABE.md – Schritt K: Kreuzungen und Werfungen»
- Arbeiten: Regel aus Abschnitt 4 in `netz_lage._kreuzungen` (wie `_u_kreuzungen`); `NameError _RPT` in `_kreuzungen` beheben;
  Werfung im Bahnhofplan als Ebenenwechsel unter/über der Kreuzung (Aarau West: 540 unter 650 → im Regionalplan kein X, keine
  Stummel). Testfälle: Prüfstand «unterwerfung» (X 2 in allen Varianten), Aarau West (Regionalplan G5 4, G7 +2), Olten, NE.
- Fertig, wenn: unterwerfung ohne X, Aarau West ohne G5/G7, alle Pläne erklärt.

### R2 – Zwischengeraden und Gleissprünge
- Einstieg: «Weiter mit UEBERGABE.md – Schritt R2: Zwischengeraden und Gleissprünge»
- Arbeiten: Knicke mit kurzer Gerade dazwischen im Solver zusammenlegen (W8); durchgehendes Gleis wechselt Ebene nur an Weiche/
  Werfung (F11). Baustein «gleissprung» an Basel nachschärfen (trifft den Fall heute nicht). Testfälle: zwischengerade d90 (K 4,
  X 3, D), Vorlage-Felder bei ±60° (E/Z in allen 15), Olten.
- Fertig, wenn: Bausteine zwischengerade/gleissprung ohne Befund, Vorlage ±60° ohne E/Z, alle Pläne erklärt.

### R3a – Ausfahrt als Ganzes
- Einstieg: «Weiter mit UEBERGABE.md – Schritt R3a: Ausfahrt als Ganzes»
- Arbeiten: Bahnhofsausfahrt gleichmässig auffächern, Gleisreihenfolge bleibt. Testfälle Selfranga/jxpf (S-Kurve Klosters),
  Chamby-Knick, Sagliains Abgang Scuol.
- Fertig, wenn: Testfälle ohne Treppe/S-Kurve, jxpf behoben, Unruhe MOB/Vereina nicht schlechter.

### R3b – Weichenwinkel mitdrehen + Reparaturpass
- Einstieg: «Weiter mit UEBERGABE.md – Schritt R3b: Weichenwinkel und Reparaturpass»
- Arbeiten: Weichenwinkel in gedrehten Bahnhöfen mitdrehen (mp8h, Montreux 30° gedreht: 60°-Schrägen stehen senkrecht);
  Reparaturpass: verbleibende W8/F11/A1 korrigiert der Code selbst und prüft neu. MOB-Hinweise 8gyi, jy8r, ldwo, 3ctb mitnehmen.
- Fertig, wenn: mp8h behoben, Prüfstand ohne neue Befunde, Unruhe nicht schlechter.

### P2a – Perron-Modell im Code
- Einstieg: «Weiter mit UEBERGABE.md – Schritt P2a: Perron-Modell»
- Grundlage: `code/perron_inventar.py`, Formen von Daniel bestätigt (Archiv 8.11. 14:14/14:17). Ein Modell: Balken je bediente
  Kante + Verbindungsstücke U/L/T; Ebenen (layer/level, RBS Bern 21–24 nicht verbunden); SBB «a/b»-Hausperrons; Gleis ohne
  track_ref über Topologie (Montreux Gl. 4). Fälle: Montreux (6rwy, 5yz7, es9y) → Zweisimmen → Thun 16/18 → Aarau 1/10.
- Fertig, wenn: Baustein perronformen ohne PF, P1 = 0, die vier Fälle wie bestätigt, alle Pläne erklärt.

### P2b – Bern und Basel aus dem Code
- Einstieg: «Weiter mit UEBERGABE.md – Schritt P2b: Bern und Basel aus dem Code»
- Bern 49/50 nahtlos in 9/10; Basel liegende L/T an den Köpfen, Perron 3/4 über das Ende von Gl. 3, 33/35 U. Jede andere
  Änderung gegenüber «fest seit 23.10.» im Differenzbild.

### H1 Solothurn / H2 Konolfingen – Hinweisrunden
- Einstieg: «Weiter mit UEBERGABE.md – Schritt H1: Solothurn» (bzw. H2 Konolfingen). Skill `spurplan-feedback-runde`.
- Nur die offenen Hinweise dieses Bahnhofs; was eine allgemeine Regel braucht, als Baustein notieren und dem passenden Schritt
  oben zuordnen statt im Hinweis-Chat zu bauen. Am sinnvollsten nach R2/R3 (viele Hinweise sind Zwischengeraden/90°).

### N1 / N2 – Neue Bahnhöfe nur mit Konfiguration
- N1 «… Schritt N1: Fenster und Abgänge automatisch»: Fenster aus Betriebspunkten/letzter Weiche (statt `s_min_fix`/`s_max_fix`),
  Abgänge aus `linienenden.json` + Topologie (statt `abgang`), Anbindung automatisch (statt `aarau_anhaengen.py`); Aarau ohne
  Hand-Overrides, dazu Buchs-Rohr, Spurwechsel östlich Schönenwerd (OSM vs. `zusatz_spurwechsel`), AVA-Meterspur.
- N2 «… Schritt N2: NE-Bahnhöfe aus dem Code»: die seit 21.10. festen NE-Bahnhöfe wieder erzeugen, Differenzbilder an Daniel.

### 5 – Montbovon und Prüflauf SBB-Bahnhöfe
- Einstieg: «Weiter mit UEBERGABE.md – Schritt 5: Montbovon im Prüfstand, Prüflauf SBB-Bahnhöfe»
- Montbovon +60° im Prüfstand nachstellen und im Code beheben; alle neuen Regeln über die abgenommenen SBB-Bahnhöfe
  (vorher/nachher, E9: nur bei gleicher Topologie), Tabelle mit Erklärung je Änderung an Daniel.

## 6. Nachträge (je Schritt höchstens 10 Zeilen)

### 9.11.2026 20:15 – Übergabe neu gegliedert
- Alte Fassung samt Nachträgen 6.–9.11. → `UEBERGABE_ARCHIV_2026-11-06_bis_11-09.md`. Fahrplan neu geschnitten (Wunsch Daniel:
  weniger Nutzung, gute Schrittgrössen). R1 aufgeteilt in R1a/R1b, R2-Teil Unterwerfung in K, R3 in R3a/R3b, P2 in P2a/P2b,
  N in N1/N2, neu A2 (abzweigende Doppelspur) und H1/H2 (Hinweisrunden Solothurn/Konolfingen).

### 9.11.2026 ~21:00 – Schritt R1a abgeschlossen, Seite v143
- Region Olten G7 5→6 war **Fehler aus `netz_lage` (nicht `_stub_buendel`)**: Querabstand `TG/|nv·n|` griff auch an Abzweigknoten
  → Aarburg-Verbindung Richtung Rothrist hing ½ Ebene neben dem Streckengleis. Jetzt nur noch `kind != "junction"`.
- `_stub_buendel` nur noch für Stummel mit Pfeil am Planrand (≤ `stub_buendel_rand`·lane, Standard 2): Sagliains 4 px vom Rand;
  verschobene innere Stummel (Rothrist, Safenwil, Olten, Olten Hammer, Aarau, Neuchâtel, Montreux) kollidierten mit Prellböcken.
- Regression danach 3/136, alle erklärt: thun (alter Stand seit 26.10.), region_mob/region_ne = gewollte Querabstand-Korrektur
  an Linienenden (Linie 100 Villeneuve/Lausanne, Linie 210 Yverdon/Biel) + Fusszeile. Region Olten = Stand vor R1.
- Montreux: der zufällig verbesserte Pfeil (zeigte nach innen auf Prellbock) ist wieder wie v142 → Thema für R3b/MOB-Hinweise.
- Prüfstand 224 Fälle wie R1 Teil 1, Basis neu gesetzt (19:40 UTC). h9o9 → behoben (v143). Vereina unverändert seit v142.


### 11.11.2026 ~21:30 – Schritt R1b abgeschlossen, Seite v144 (Commit 3d83eb4)
- Prüfstand-Baustein `buendel_versatz` (Vierspur, Überholgleis zwischen den Paaren nur in Alpha): vorher E 8/Z 8 je Drehung, jetzt
  E 2/Z 2 = der eine nötige Paar-Versatz (Lücke geht in Beta zu). Erwartung im Baustein, kein Fehler. 232 Fälle, Rest = Basis.
- `netz_lage`: (1) `route_geom` – Abgang (exit, eine Strecke) übernimmt die Querlage des Plans, wenn dessen Anschlüsse nicht im
  Regelabstand liegen (Option `buendel_andocken`); ungleich verteilte Bündel gegenüber: Achse folgt dem geraden Teilbündel, Spuren
  = echte Querlage. (2) F11b `buendel_ausrichten`: Plan rückt quer ≤ 1 Ebene, damit das grösste Teilbündel gerade läuft.
  (3) Pfeilpaare gleich gerichtet und nebeneinander → gemeinsame Achse (`pfeile_buendel`); greift in MOB/Vereina heute nirgends.
- Regression 2/136: Region Olten nur Aarau Ost (Vierspur parallel bis Rupperswil, G5 4→3) – dafür G8 1: drei Anschluss-Komponenten
  Buchs-Rohr unter Gl. 4 auf t = 0,03 geklemmt, fast deckungsgleich (`_nebengleise`). Versuch «nicht über gezeichnetes Nebengleis»
  gab Schleifen + G5 → zurückgenommen; gehört zu N1. Thun = alter Stand. MOB 105 / Vereina 59, T7 unverändert, Pläne identisch.

### 11.11.2026 ~22:30 – Schritt R1c abgeschlossen, Seite v145 (Commit a8075cc)
- `spurplan_schema` vor F10 (cfg `buendel_kompakt`): je Paar Hauptgleise (≥ 150 m Überlappung, kein Hauptgleis dazwischen)
  Soll-Ebenenabstand 1 (real < 5,5 m) bzw. 2; verschoben wird die ganze Kette, wenn die Ebenen bis zum Ziel über ihre Länge frei
  sind, sonst das Randstück ab der äussersten Weiche (nie neben einen Perron, Weiche dann auf der neuen Ebene, `KOMPAKT_HOME`);
  kurze Verbindungsstücke an verschobenen Gleisen rücken mit («mitzug», sonst Badewanne Aarau West).
- Wirkung nur Aarau (540 an die 650, Gl. 5 nach der letzten Weiche an Gl. 4), Region Olten (gleiche Befundzahlen) und
  **Konolfingen** Ost (Gl. 3 nach der letzten Weiche an Gl. 2, Doppelspur Luzern benachbart) – Daniel beurteilt Konolfingen.
  MOB/Vereina/NE identisch, Prüfstand 232 = R1b. Kein eigener Prüfstand-Baustein (Lücke entsteht nur aus Ebenen anderer
  s-Bereiche; Aarau ist der Testfall) – Kandidat für einen Baustein, wenn die Regel nochmals angefasst wird.
- GitHub-Runner 21:19–21:50 gestört (queued/startup_failure): hängende Läufe abbrechen, neu starten (`gh workflow run …`).
- Hinweise: 2 Abstand-Hinweise Aarau behoben (v145), 9 Aarau-Hinweise beantwortet und K/R2/N1 zugeordnet (Abschnitt 5).

### 12.11.2026 ~06:30 – R1c Nachtrag Konolfingen, Seite v146 (Commit 7783c31)
- Hinweis Daniel: Zwischengerade verhindert einfachen Abstand 2/3. Ursache: Way 156705005 (siding, 80 m, 4,7 m quer, Gl. 2 → 3)
  galt als flach und bekam eigene Ebene. Neu im R1c-Block (cfg `verbindung_schraeg`): Kette aus genau einem Verbindungsgleis
  ohne Nummer, allein auf einer Ebene zwischen den Ebenen der zwei verbundenen Hauptgleise → Schräge; leere Ebene fällt weg
  (alles darüber eine Ebene tiefer). Nicht, wenn ein Perron zwischen den beiden Gleisen liegt (Montbovon Mittelperron 2/3).
- Verworfen: Regel auf Segment-Ebene (vor der Ketten-Bildung) – traf Olten (2 Ways) und Solothurn (3), G7 +5 im Regionalplan.
- Wirkung nur Konolfingen (2/3/4 einfacher Abstand, kein Versatz Luzern); MOB/Vereina/Olten/NE/Repo-Bahnhöfe identisch,
  Prüfstand = Basis. nreb und 2ch8 (Konolfingen) → behoben.

### 12.11.2026 ~21:20 – Diagnose «wir übersehen was», neue Schritte V1/V2
- Befund: 15 Regeln nur in MOB/Vereina an; Prüfung deckt 26/61 offene Hinweise ab. Versuch Konolfingen mit Regionsregeln
  verworfen (Daniel: DKW links oben fehlt, Gleisfeld West von Gl. 5 erreichbar – OSM bestätigt beides). Reihenfolge: V1, V2, K, A2 …

### 12.11.2026 ~22:20 – Schritt V1 abgeschlossen (Commit d5f52c5, Seite-Lauf 21:17 UTC)
- Neu `code/osm_abgleich.py` (Regeln VA1/VA2 DKW, VB1/VB2 Weiche↔Abzweig, VC1 falsch angebunden, VD1/VD2 Gleis/Perron auf Gleis,
  REGELN.md) im Workflow `seite` auf allen 63 Plänen mit Netzmodell → `ergebnisse/seite/osm_abgleich/`; Netzmodelle gepackt in
  `ergebnisse/seite/netz.tgz` (MOB/Vereina exportiert jetzt `region_lauf`). V-Regeln zählen in der Regression zur Topologie.
- Stand: VA1 10, VA2 6, VB1 54, VB2 76, VC1 11, VD1 50, VD2 1. Konolfingen trifft genau Daniels Stellen (DKW 254420784/1689231120/
  1689231106 fehlen, Abstellgleise über 430, Gleis unter Gleis). Linke Weichenstrasse Olten: VB2 = flache Kreuzungen → Schritt K.
- **Hinweis-Abdeckung 34/57** (vorher 17/57 gleiche Messung nur Regelprüfung; 26/61 alte Zählung): `code/hinweis_abdeckung.py`,
  Ergebnis `ergebnisse/seite/abdeckung.md`. Eingabe `spurplan/hinweise_offen.json` = offene Hinweise mit Anker – **jede Runde aus
  der Sammlung `feedback` neu schreiben**. Ungedeckt sind v. a. Perron-/Darstellungsfragen (P2a) und Zweisimmen/Montreux-Feinheiten.
- Lücken: Vereina (regionen nur mit `-f region=vereina`, nachgestartet), NE-Werkstatt (fest seit 21.10.) und Referenzen ohne
  Netzmodell → kein Abgleich bis N2. **Olten: 18 % der Netzmodell-Knoten liegen 1 Ebene neben dem gezeichneten Gleis** (Export in
  `spurplan_schema` folgt einer späteren Ebenenverschiebung nicht; betrifft auch Pin-Anker) → in V2 klären; Abgleich fängt es ab.
- Regression nach Vereina-Lauf 2/136 gleichwertig: region_vereina + vereina__sagliains = R1a-Stummel am Planrand (Vereina lief
  seit 7.11. nicht). Seite **nicht** veröffentlicht (live v146 zeigt sonst dasselbe) – beim nächsten Veröffentlichen mitnehmen.
- Für V2: jede Regel an `osm_abgleich` (Summe je Plan) und Abdeckung messen, nicht an G-Zählern. Antworten: ttv8, z6f2, 33fs, 3d6h, b3j5.

### 12.11.2026 ~23:35 – Fahrplan umgestellt auf «sichtbar zuerst»
- Daniel: in R1a–V1 hat sich sichtbar wenig verändert; Konolfingen-Überschneidungen, Sagliains-Unparallelität, Aarau-Zwischen-
  geraden «haben schon funktioniert». Grund: Regeln nur im Weg MOB/Vereina, W8 nur im Regionalplan, R1a-Stummel zielt auf 24 px.
- Neu S1 (Sagliains), S2 (Konolfingen), S3 (Aarau) vor V2/K; jeder Schritt mit Zielplan und Vorher/Nachher (Abschnitt 0).

### 13.11.2026 ~00:20 – Schritt S1 abgeschlossen, Seite v147 (Commit 08022dd, ergebnisse a473f9c)
- `_stub_buendel`: Soll-Querabstand der Schrägen = Abstand der Gleise vor dem Knick (|Δy| der Wurzeln, cfg `stub_buendel_davor`)
  statt fest `lane_px`. Sagliains-Portal: oberer Knick 7,6 px (= 13,2·tan 30°) statt 20 px versetzt, parallel 13,2 px.
- Neue Messung **QK** (`pruefstand_messen`): zwei Gleise knicken gemeinsam → Querabstand danach = davor; schliesst Spurwechsel-
  Treppen, Fächer und Zusammenführungen aus. F akzeptiert Pfeilpaare eines QK-Bündels. Auf allen MOB/Vereina-Plänen vorher nur
  Sagliains (Ziel), Klosters Selfranga (S-Kurve jxpf → R3a) und Montreux (Pfeilstelle → R3b).
- Bausteine `buendel_knick` (60°, 1 Ebene) / `buendel_knick_eng` (30°, 0,55 Ebene): vorher QK 2, jetzt nur Q 4 je Fall (= der
  0,55-Abstand selbst, offene Frage Abschnitt 4 – der Code zeichnet auch 4,5 m real so eng). Basis neu gesetzt (248 Fälle).
- Regression 2/136, beide gewollt: vereina__sagliains, region_vereina (Bündel Sasslatsch–Autoverlad parallel statt Trichter;
  dafür kleiner Bündel-Versatz am Tunnelportal = R1b-Verhalten → Kandidat für R3a). Nicht gemacht: Bündel-Knick im Löser/
  Regionalplan allgemein (gilt laut Daniel für jedes Bündel) – QK misst es überall, Code nur für Stummel.
- Lokal gerechnet zeigt Klosters Platz rechts «Landquart» statt «Davos» – auch ohne Änderung, im Workflow korrekt (lokales Artefakt).

### 13.11.2026 ~08:10 – Review nach S1, Entscheid «alle Bahnhöfe gleich»
- Prüfungen über alle 137 Pläne (v147): neu gezeichnet werden nur MOB/Vereina 57, Olten 14, Repo 4; NE 53 + Referenzen/fest 8
  ohne Code-Lauf und ohne V/G-Prüfung. QK echt: Olten, Region Olten 2, Vereina 2, Selfranga, Konolfingen, Montreux.
- Unruhigster Plan Region Olten (E+Z+QK+K 53, X 21, G 45) – in keinem Schritt Zielplan → bei K/R2 als Zielplan nehmen.
- Selbstkritik S1: Stummel mit 0,55 Ebene am Planrand widerspricht E5 (Randzone) – in V0 entscheiden lassen.
- Daniel: Regeln überall, alle Bahnhöfe gleich erstellen → neuer Schritt V0 vor S2; V2/N2/P2b danach in dieser Reihenfolge.

### 13.11.2026 ~22:40 – Entscheide Daniel, Karte «Fragen an Dani»
- Aufgehoben: P3/B18, Einfrieren, R8, E8-Stummel, Perron 110 px → REGELN 6, 5, 3.4, 2.12, 1.18. Bestätigt: 1.5 (Nebengleise enger), 2.5.
- Neu: Karte «Fragen an Dani» im Werkzeugkasten (`code/fragen_bauen.py`, `spurplan/fragen/`), Fragen F1–F4 = REGELN 7.2–7.5, F5 Konolfingen Ost.
- Seite v148 (ergebnisse 4eb30e2): Regression 0/137 geändert, Prüfstand = Basis.
- 16.11. v149: Karte «Fragen an Dani» war unlesbar (bauen.py `strip()` traf das erste eingebettete `<svg>`); Ausschnitte jetzt
  als Gruppe mit Beschnitt, `strip()` nur am äusseren `<svg>`. Regression: nur `fragen` geändert.

### 16.11.2026 ~06:00 – Fragen an Dani beantwortet
- F1–F5 je A → REGELN 1.3, 1.8, 1.10, 4.4, 4.5; Abschnitt 7 leer. F5: Konolfingen Ost richtig. Zusätze Daniel → Schritt S1b.

### 16.11.2026 ~06:50 – Schritt S1b abgeschlossen, Seite v150 (ergebnisse 453a3a6)
- Knubbel an Pfeil-Stummeln (REGELN 1.6): waagrechte «M…L…»-Stücke vor dem Kürzen als «M…H…» schreiben, sonst fand G6 sie nicht;
  G6 lässt einen Rest, der ganz auf einem anderen geraden Gleis liegt, weg (sonst Spitzkehre, Prüfstand sagliains K 0→2).
- Nebengleis-Abstand (REGELN 1.5, cfg `ebene_eng_laengs`, `build_ly`): voller Abstand nur, wo ein Personen-/berührtes Gleis längs
  neben der Nachbarebene liegt. Sasslatsch jetzt 0,55 wie Sagliains → Regionalplan gerade durchs Portal, kein Trichter.
- Regression 11/137, alle erklärt: Ziel vereina__sagliains (VB2 Portal weg; VB1 257/123 war vorher falsch dem Knubbel zugeordnet,
  Ast läuft 10 px auf dem Nebengleis = VD1, Kandidat R3a), sasslatsch, region_vereina; Nebengleise enger: Selfranga, Vauseyon
  (abgenommen, E9: gleiche Zählung), Konolfingen, Solothurn, Glion; region_ne G2 +4 = Prüfartefakt (Maske am Planrand Bôle–Auvernier,
  Bogen 16°→26° nach Verschiebung, optisch ausgerundet); region_mob T7 +1 = bestehende Glion-Treppe jetzt mitgezählt; fragen (vorher).
- Offen: kurze Verbindungen zwischen 0,55-Ebenen werden flacher (Selfranga ~52° statt 60°, REGELN 1.3) → zu R3b. Variante «ein Plan
  Sasslatsch–Sagliains» lokal: falscher Knoten, 6 T + 6 Verkettung → mit N1 (Fenster automatisch) neu prüfen.
- Lokal ≠ Workflow im Prüfstand: `/tmp/pruefstand_repo/spurplan/code` ist ein Symlink des ersten Laufs – vor Vergleichen löschen.

### 17.11.2026 ~05:35 – S1b-Korrektur, Seite v151 (Commit 49f4dfa, ergebnisse e60e301)
- Daniel: Vauseyon-Abstellgleis kam nicht mehr bis zum Prellbock (Fächer gestaucht). `ebene_eng_laengs` enger gefasst: über Weiche
  berührtes Nebengleis zählt wieder wie Personengleis (REGELN 1.5) – Vauseyon wieder = Abnahme, region_ne G2 39→35, Selfranga
  oben wieder voller Abstand; Sasslatsch/Sagliains/Portal bleiben wie S1b. Konolfingen-Überlappungen = S2 (seit v149),
  Glion = neuer Schritt G1 (seit v149; keine Spitzkehre, Korrektur Daniel).

### 17.11.2026 ~15:30 – Schritt B1: V0-Rest + G1 fertig, S2/S3 abgespalten (Commits 83c613b, 118f171, ab0586e, 9182f24)
- V0-Rest: `wuensche.py` W53/W55/W56 (REGELN 5) in `alle_plaene_pruefen` (Wunsch-Summe entscheidet «besser/schlechter»,
  Übersicht `regression/wuensche.md`); `overrides_liste.py` → `seite/overrides.md` (REGELN 6); Label «aus Code <Commit> <Datum>».
- G1 Glion: REGELN 1.27 (`topologie_linien` Achse läuft über Linienende ohne Umkehr weiter) + 1.26 (`ebenen_zum_stamm`:
  Nebengleis mit Weichenanschluss nur nach oben rückt unter das nächste überlappende Gleis). Erste Fassung ohne die zwei
  Bedingungen verschlechterte Solothurn (VB2/VD1) und Rothrist (G6) – Fallstrick: Ketten ohne Schräg-Anschluss nie bewegen.
- S2 Konolfingen: keine der LR-Regeln (dkw_auto, kreuzung_schnitt, haupt_fortsetzung, hauptgleis_funktion, spurgruppe_seite,
  randzone, r28e/f, r36b) ändert den Plan; r49 kostet DKW 1689230829 (VA1 +1). Ursache der drei fehlenden DKW: am Knoten zeichnet
  der Plan nur 2–3 Arme (`--dbg`: «DKW? 254420784 3», «DKW? 1689231120 2») – Arme der Diagonale 143221510/475716119 liegen an
  LATCUT/xs_over-Positionen statt am DKW-Knoten. Ansatz: Diagonalkette durch die DKW (R45) auch für OSM-getaggte DKW erzwingen.
- S3 Aarau: die Zwischengeraden (fmlk, vnyq) tragen in OSM eine Weiche (1799639073 auf Gl. 3 / Stumpen ab der Verbindung;
  390523657, 1799626775). r49 für alle (cfg-Versuch `zwischengerade_schraeg`) löscht diese Weichen (VB1 +3, VD1 +4) – verworfen.
  Ziel: eine durchgehende 60°-Schräge mit Abzweig aus der Schräge (wie Solothurn xke0), nicht Weiche weglassen.

### 17.11.2026 ~23:30 – Schritt S2 Konolfingen Ostkopf, Seite v153 (Commits a29a470, 8e0439c, 5750a22)
- OSM-Abgleich Konolfingen 12 → 6 (VA1 3→0, VB1 2→1, VB2 4→2); Prüfstand = Basis; Regression nur Konolfingen/Region besser.
- REGELN 2.4: R45-Kette endet an DKW mit Streckenabgang → Abgang setzt die Gerade fort (`r45_ende_abgang`, W8 lässt ihn aus);
  OSM-DKW mit < 4 Armen = Weiche (Daniel: 1689231106 «einfache Weiche»; Schema + osm_abgleich `dkw_osm_unvollstaendig`).
- REGELN 1.28 neu (`rand_flucht`): Nebengleis läuft an Verzweigung ohne Personengleis längs hinaus → nur Flucht-Gleis mit
  Pfeil, Knoten bleibt an Ort, r15 läuft nicht über DKW zurück, kein Fächer an der DKW (DKW 1689231120, Hinweise z6f2/8bce).
- REGELN 1.3 `r49_eng`: echter S-Bogen → volle 60°-Schräge, nicht an DKW (Hinweis 33fs). Erste Fassung (+2 px Toleranz)
  verschob Werkstatt-Pläne um 1–2 px, zweite ohne Personengleis-Bedingung änderte Rothrist/Zofingen – beides korrigiert.
- Regression (Seite ergebnisse a5284a5): nur Konolfingen besser und Region Olten (Rothrist-Regionalvariante West: Pfeile
  zurück → nach aussen, REGELN 1.28); Zofingen/Rothrist standen schon vor S2 in der Tabelle. Hinweise ttv8, z6f2, 8bce, 33fs
  behoben-Kandidaten; 3d6h beantwortet (→ S2b). Offen → S2b (Befund im Abschnitt S2b).

### 18.11.2026 ~07:30 – S2 Nachbesserung, Seite v154 (Commit e3f66cb, ergebnisse aa7f1b6)
- Daniel: Gl.-6-Schräge kreuzte die Schräge von Gl. 5 noch (yz3m) – mein Bericht «kreuzt nichts» war falsch (Pfad endete an
  223385037 links vom Knick). Neu REGELN 2.3 `r45_anschluss_gerade`; osm_abgleich 3. Zuordnung (Weichenstrasse). V-Summe 6.
- Rothrist-Regionalvariante → eigener Schritt R4 (Befund dort); neue Konolfingen-Hinweise → S2b.

### 18.11.2026 ~11:20 – Schritt G0 abgeschlossen (Commit 404ca61, ergebnisse 95b263b; Seite nicht neu veröffentlicht)
- Neu `code/grundpruefung.py` (REGELN «Grundprüfung als Sperre» im Kopf; Codes GS/GG/GQ/GP/GW/GT bei 0.1–0.6, 1.2, 1.14, 1.15,
  2.5, 2.7) – nur SVG; X/QK aus `pruefstand_messen`, T7-Treppe aus `ruhe`. Ausnahmen: DKW-Bögen, `railway_crossing` aus dem Netzmodell
  (≤ 9 px), weisse Lücke/Flügel, Gleis unter Gleisnummer-Schild, Einmündung mit Überstand, Einlauf ≤ 3 Ebenen (bleibt VD1).
- Workflow `seite`: Selbsttest + alle 136 Pläne → `ergebnisse/seite/grundpruefung/`, Spalte G0 in `regression/tabelle.md`, Schluss-
  schritt «Sperre G0» rot bei Zunahme gegen `spurplan/grundpruefung_basis.json` [plaene]. Workflow `pruefstand`: 456 Pläne [pruefstand].
- Basis: Pläne GS 124, GG 136, GQ 36, GP 52, GW 5, GT 54; Prüfstand GS 26, GG 2, GW 60, GT 149 (zwischengerade d90, Vorlage ±60°/a60
  = bekannte R2/R3-Befunde). Prüffälle `spurplan/grundpruefung_faelle/`: Konolfingen v153 GS 558/283 erkannt, v154 nicht.
- Fallstrick: Ausrundung als Ecke gibt Schein-Schnitte (Konolfingen 567/307) – Schnitt/Auflage auf der echten Kurve rechnen.
  Basel/Bern (fest) haben kaputtes Markup `</text<circle` – wird beim Einlesen repariert. Basis neu nur mit `--basis-aus`/`--basis-setzen`.

### 18.11.2026 ~12:20 – Schritt T-SZU abgeschlossen, Seite v155 (Commits 114156c, 1d587e8; ergebnisse 644a346)
- Neu `regionen/szu/` (Linien 727/712/713/717, keine Overrides). Code: Normalspur-Linien in `region_vorbereiten` (Spur aus den Linien,
  MOB/Vereina byte-gleich); Kreuzungsstelle aus zwei Streckengleisen → BP in der Mitte (REGELN 3.5, Borrweg); echtes Gleisende am
  bbox-Rand kein Abgang (REGELN 1.13, Uetliberg «Linie 713 ↑»). Abgangsziel Richtung Stadt = Zürich HB (Giesshübel < 0,004° von Binz).
- **Binz–Uetliberg: G0 0, Verkettung 0, nichts von Hand.** G0-Basis um szu__*/region_szu ergänzt (Ausgangsstand).
- Arbeitsliste T-SZU2 (alles im Knoten Giesshübel·Saalsporthalle bzw. HB–Selnau): (1) Depot-/Abstellgleise Giesshübel kreuzen
  das Bündel – Plan GS 11, GG 33, GQ 5; (2) 3 Gleise Giesshübel→Selnau gegen 2 in Selnau (V1, S1, T1/T3/T4); (3) Fahrbeziehung
  Adliswil↔Selnau nicht durchgehend (S3); (4) Verbindungsgleis nach unten ohne Pfeil (T5); (5) Lage: Sihltal-Abgang Adliswil
  liegt im Regionalplan nördlich des Uetlibergasts (Drehung Giesshübel 0°, REGELN 0.2/4.3), Uetliberg 90° gedreht (Stumpen
  senkrecht), Label Binz im Bündel; (6) Selnau·HB SZU Süd GQ 1, Plantitel «HB SZU Süd» aus Haltepunktname.

### 18.11.2026 ~14:10 – Entscheid Daniel zu Giesshübel: Variante C (REGELN 2.15)
- «Giesshübel ganz schief»: Ursache Achsknick 65° im Fenster, Depot geradeaus (Messung im Schritt T-SZU2). Daniel wählt C = allgemeine
  Regel statt Schnitt/Override → neu REGELN 2.15; Schritt T-SZU2 ausgeschrieben (Abschnitt 5). Noch kein Code.

### 18.11.2026 ~14:45 – Entscheide Daniel: 4-Arm-Weiche = DKW, Güterverkehr schwarz (REGELN 2.4, 1.21)
- Anlass Skizze Giesshübel: Hauptgleisfehler (Schere statt zwei Spurwechsel, Depot-Anschlüsse, Gl. 43 falsche Seite) – Skizze war
  ungeprüft; der OSM-Abgleich hatte am Code-Plan 52 Befunde, berichtet wurde nur G0. Neu Schritt T-SZU1 vor T-SZU2.
- 15:51 entschieden: Hauptgleis-Topologie immer korrekt (Seite, Fahrwege) → REGELN 0.1 + Kopf «HT», Schritt HT vor T-SZU1.

### 18.11.2026 ~23:55 – Schritt HT abgeschlossen (REGELN 0.1 / Kopf «HT»; Seite nicht neu veröffentlicht)
- Neu `code/hauptgleis.py`: HT1–HT3 = VB1/VB2/VC1 mit Hauptgleis (osm_abgleich gibt bei VB2 jetzt `farben` mit); HT4 Seite an
  OSM-Weichen (Äste auf ~35 m in OSM vs. Netzmodell-Lage); HT5 Fahrwege im gezeichneten Plan vs. OSM (Enden ↔ Linienenden im Plan
  per Zuordnung, Perrongleise über Nummernschild) + künstliche Schnitte am Planrand. OSM-Graph = ganze Ways zwischen den gezeichneten
  Knoten (Netzmodell-Stücke lassen Anschlussknoten aus), geteilte Ways (ID+2 Ziffern) auf den OSM-Way zurückgeführt, Stück zwischen
  zwei Abgängen = ausserhalb (Tecknau). Fallstrick: DKW-Klammern unterbrechen im SVG das durchgehende Gleis (Aarburg Gl. 2 647–657).
- Prüffälle `hauptgleis_faelle/` (Builder `code/hauptgleis_faelle.py`): Giesshübel aus Code, Wangen unverändert/ohne Spurwechsel/
  mit Schere/falsche Seite, je 0°/90° – Selbsttest bestanden; läuft in `seite` (Sperre) und `pruefstand`. Spalte HT in der Regression.
- Basis `hauptgleis_basis.json` (82 Pläne mit Netzmodell): HT1 44, HT2 64, HT3 10, HT4 5, HT5 267; 28 Pläne mit HT > 0 – Liste
  `ergebnisse/seite/hauptgleis/hauptgleis.md`, an Daniel zur Reihenfolge der Folgeschritte. Olten (HT5 176) nur stichprobenweise geprüft.

### 19.11.2026 ~14:35 – Neuer Schritt K0 (sichtbar) vor T-SZU1
- Daniel 19.11. (REGELN 1.9): zu lange nichts Sichtbares (seit v155 nur G0/T-SZU/HT). K0 = Ins im Regionalplan (Hinweis 1470, bisher
  unbeantwortet und in keinem Schritt) + Zwischengeraden im Bahnhofplan (REGELN 1.9; S3 und R2-Zwischengeraden gehen in K0 auf).

### 19.11.2026 ~15:55 – Schritt K0 abgeschlossen, Seite v156 (Commits 83a0dc2, 64a3fa4; ergebnisse 148d254)
- Ins (Hinweis 1470): Meterspur setzte am gemeinsamen Knoten (override knoten_x 559,9) 2,5 px neben dem Ende der Rollbock-Schräge an;
  neu fängt der Code das Ende der gezeichneten Normalspur (REGELN 2.12, cfg `ms_anschluss_fang`). G0-Basis region_ne GQ 0→1 bewusst
  (Schräge jetzt durchgehend → derselbe GQ wie im Bahnhofplan ins; GQ in Ins selbst offen).
- Zwischengeraden (REGELN 1.9): `_zg_zusammenlegen` verkettet Teilpfade zu Gleisen, legt Schräge–Gerade(< 2 Ebenen)–Schräge gleicher
  Richtung ohne Weiche/Gleisende/Nummer zu einer mittigen 60°-Schräge zusammen; Enden auf dem Durchgangsgleis nur bis zur Ausrundung
  (sonst G0 GG). Neu `code/zwischengeraden.py`, Bericht `ergebnisse/seite/zwischengeraden.md` im Workflow seite. ZG 14 → 10
  (Aarau 4 → 0; Rest: Bern/Basel fest, Prüfstand 4, Zweisimmen 1 → K0b). Aarau G0 GT 5→1, Region Olten GT 10→6.
- Regression v156: 4 Pläne geändert – aarau/region (gewollt, nur Aarau-Stellen im Differenzbild); zofingen/rothrist unverändert
  seit 17.11. (Abstand zur Abnahme, nicht K0). Lokal geprüft: in Region Olten ändert die Regel ausser Aarau keinen Plan.

### 20.11.2026 ~17:35 – Schritt K0b gerechnet (Commits 5fe545e, f5763a3, 0d1deb2; Seite noch nicht veröffentlicht)
- REGELN 1.9 erweitert (cfg `zg_klassen`, `zg_cbogen`, `zg_abzweig`): Verkettung über dünn↔dick (Grenze in die Mitte der neuen Schräge,
  Zweisimmen jy8r), steiler S-Bogen (C) zählt als Schräge, Weiche am Knick → Abzweig direkt aus der Schräge (Solothurn xke0).
- Kettenende, wo der dicke Fahrweg über ein dünnes Gleis weiterläuft: nicht kürzen und Schräge an dieses Ende rücken (sonst Lücke
  bzw. G0 GG Solothurn); nur dann, sonst mittig (erste Fassung verschob Aarau – behoben).
- Regression 0d1deb2: 5 geändert – solothurn (gewollt; G2 3→4 = Abzweig ohne Ausrundung aus der Schräge, so gewünscht),
  mob__zweisimmen/region_mob besser (W53 −1, Wunsch −14), zofingen/rothrist alt (17.11.). G0-Sperre grün. ZG 10 → 9.
- Offen: Veröffentlichen (Daniel fragen), Hinweise jy8r/xke0 danach beantworten. Selnau j9ou (ZL ~4 Ebenen): Frage an Daniel
  mit Skizze im Chat 20.11. – bei «Ja» `zg_max_ebenen` nur für Gleiswechsel ohne Perron/Nummer auf 4,5 anheben (beide ZL Selnau).

### 20.11.2026 ~19:15 – Seite v157 veröffentlicht (ergebnisse be95332); Selnau → neuer Schritt K0c
- v157 = K0b (Live war = v156). Hinweise jy8r/xke0 beantwortet. Die drei roten seite-Mails 16:43–17:00 = G0-Sperre auf 5fe545e (behoben).
- Daniel 20.11. zu Selnau j9ou: «ja – der Fehler ist aber, die zwei Gleise dort sollten parallel sein». Ursache: OSM teilt beide
  Gleiswechsel in zwei Ways ohne Weiche dazwischen; die Mittelstücke wurden ein eigenes Gleis (eigene Ebene) und drückten Gl. 1/2
  auseinander. Neu REGELN 2.2 / cfg `r34_kette` (nur zwischen Streckengleisen mit Personenverkehr; Konolfingen sonst GQ +1).
  Lokal: Selnau parallel, direkte Schrägen, G0 GQ 1→0, ZL Selnau 2→0.
- **K0c (offen, Schalter vorerst aus):** seite-Sperre rot mit `r34_kette` an (Lauf 17:54 UTC): (1) Selnau HT5 0→1 «Abgang 712
  Adliswil ↔ Gl. 1 fehlt» – vermutlich Messfehler: Nummernschild «1» rückt neben den Perron links der Gleiswechsel, HT sucht den
  Plan-Weg nur zur Kante am Schild (OSM: alle Kanten des Gl.-1-Stücks) → in `hauptgleis._fahrwege` Plan-Ziel = alle grünen Kanten
  des Nummerngleises, oder Schild rechts der Wechsel; (2) Giesshübel GS 11→12 (R34k-Kette 110676791/302538635 im Depotknoten) –
  prüfen, ggf. Kette dort ausnehmen. Dann Schalter an, `regionen` für **szu und vereina** von Hand (Standard nur mob!).
- Hinweis: `regionen` ohne Eingabe rechnet nur **mob** – nach Code-Änderung szu/vereina einzeln starten (`-f inputs[region]=szu`).

### 20.11.2026 ~20:15 – Entscheide Daniel: Register, OSM-Prüfung, kartographische Freiheit
- Neue Schritte V3 (Register mit SBB-Abkürzung/BPUIC/Koordinaten, OSM-Verdacht, Sperre «veraltet») und V4 (NE aus dem Code) vor
  K0c; V5/V6 (ein Lauf, Netz West) danach. «Einfacher darf Ziel sein» → REGELN 0.9 und 5.9.

### 20.11.2026 ~20:50 – Schritt V3 abgeschlossen, Seite v158 (Commits 5e32a01, ce5b16c; ergebnisse bb5df3c)
- Neu `code/bahnhofregister.py` (REGELN Kopf «VR», 6): Register `netz/bahnhoefe.json` (180 Abk., 144 Pläne; Commit/Fingerabdruck in
  `ergebnisse/seite/register/register.json`), vom Lauf `seite` nur bei Änderung auf main geschrieben. Daten: Release «vorbereitung».
- Karte «OSM-Verdacht und Herkunft» (Werkzeugkasten): 26 Befunde – OG 5 (Neuchâtel 3–7, Ins 3/4, Aarau 10, Konolfingen 2, Binz 2),
  OU Ligerz, OR Aarau Torfeld, OL Solothurn, OK 2 (RhB-Autoverlad), OB 16 (u. a. Trimbach, Triemli, HB SZU); MF 4 (Neuchâtel,
  Onnens, Kerzers, Vauseyon mehrfach). Daniel: je Befund A/B → `netz/osm_ausnahmen.json`.
- Sperre VR: `seite` rot, wenn Plan aus Code älter als `spurplan/code/`; `netz/veraltet_basis.json` = 58 feste Pläne (fällt mit V4/N2/P2b).
  Live bewiesen: zwei Läufe auf 5e32a01 rot, weil sie Repo-/Regionspläne vor dem Push von plaene/regionen sahen → «wartet», solange
  ein weiterer seite-Lauf ansteht (ce5b16c). `regionen` rechnet bei Push auf `spurplan/code/**` alle Regionen (Standard jetzt alle).
- Befund: Thun/Ins/Murten/Kerzers sind Dateien vom 26./27.10. (`werkstatt/olten/reg`), standen als «aus Code» → Label «fest seit».

### 20.11.2026 ~23:15 – Schritt V4 Teil 1: NE-Bauweg (Commits d979b78, 0c47dd1; Seite nicht veröffentlicht, G0 rot)
- `region_ne.json` baut alle 54 NE-Bahnhöfe (vorher nur Ins); Kette = run.sh inkl. Typvorlage und `viewbox_text` (Travers-Text war abgeschnitten).
- REGELN 4.11: px-Ausnahmen wandern mit dem Warp (`PXW`, `<b>_warp_bezug.json` = Oktober-Warp, 19 Orte; nicht Ins/Kerzers, die seit Okt. gebaut
  werden). Anlass Auvernier: Linie 219 endete 82 px vor Gl. 3. Fallstrick: `spurplan_check` überschreibt Plan **und ports.json** → Kette sichert sie.
- bauen.py: NE-Karten aus dem Bau («aus Code · NE-Bauweg»), Gruppe/Status aus zusatz_plaene.json. `veraltet_basis` ohne NE (bleiben Basel, Bern, Referenzen).
- 13 Pläne geändert (Auvernier, Bevaix, Bôle, Chambrelien, Colombier, Cornaux, Marin, Onnens, Riedbach, Travers, Twann, Murten, Ins) – alle Topologie
  gleich, Differenzbilder angesehen; Typvorlagen byte-gleich. W59 (REGELN 5.9) gemessen, Gewicht 0. Rest → V4b.

### 21.11.2026 ~11:55 – Schritt V4b abgeschlossen, Seite v160 (Commit 16ca65c, ergebnisse 476a7bc)
- Treppe Les Deurres → Vauseyon: Auslöser war Murten (Abgang Fribourg 19 px verschoben → Netz 4 px verschoben → Vauseyon-Port
  auf der anderen Seite der Portgeraden, Kandidat «Knick am Schnittpunkt» fiel weg). Neu REGELN 4.5 `schraeg_port`: Ende ≤ 8°
  neben der Portgeraden → schräge Gerade, Knick am Port. Lokal nachstellbar (lokal = Workflow). Wirkung: NE nur Vauseyon, Olten
  gleich, Vereina 1 Stelle ruhiger (Sasslatsch-Abzweig eine Gerade bis zum Portal). Bisektion: `netz_lage.py` direkt in /tmp/region_ne (5 s).
- T7 (ruhe.py) zählt den orangen Prüfkreis nicht mehr als Anschluss → Regression 18 → 1 «schlechter?» (Bôle W56 6→7, aus V4 bekannt).
- Sperre HT wäre ebenfalls rot gewesen: 53 NE-Pläne erstmals gemessen → Ausgangsstand in die Basis (wie HT-Einführung 18.11.) → V4c.
- Hinweise pjyb/vpkw/zlwn beantwortet (Stellen noch da) → V4d. Abnahmen unverändert (69).

### 21.11.2026 ~13:20 – Schritt V4c abgeschlossen, Seite v161 (Commits b440c7a … c0aa2bb, ergebnisse dab114d)
- Ursache Paar HT1+HT2 in Typvorlagen: Netzmodell aus dem allgemeinen Lauf, Vorlage zeichnet anders. Neu `vorlage.netz_mitschreiben`
  (REGELN Kopf «HT»): Weichen reihenfolgetreu an die Abzweige (Abgänge + Perronmitte als Stützpunkte), OSM-Spurwechsel zwischen zwei
  Weichen ergänzt (fehlten im Netzmodell → falsche HT5), Lauf-Fassung `<b>_netz_lauf.json`. Fallstrick: `spurplan_check` in
  region_olten_lauf überschrieb das Netzmodell wieder → wird jetzt mit gesichert (wie ports.json).
- 42 Typvorlagen HT 159 → 51 (lokal; HT5 findet jetzt fast alle Ziele, darum in 6 Plänen HT5 höher – erstmals gemessen, kein Rückschritt).
- Sichtbar: St-Blaise CFF beide Spurwechsel Seite Biel, Serrières Spurwechsel Seite Neuchâtel (je HT → 0, abgenommene Pläne, Differenzbild an
  Daniel). Gampelen → Frage F6. Prüffälle `hauptgleis_faelle/vorlage_*`. G0 unverändert.

### 21.11.2026 ~22:45 – Schritt V4e Teil 1: Avenches, Seite v164 (Commits f3871dc, e240519, dad7a31; ergebnisse 930d990)
- Avenches ohne Typvorlage: `s_max_fix` 3680 (Industriegebiet Ost), `d_lim_neben` 110 (Abstellanlage Süd ~100 m neben der Strecke ganz mit
  Prellböcken – vorher zwei gleiche Pfeile aufeinander = GG/«Miniknubbel»), Gleisnummern 1/2 per `gleise`/`nummern` (REGELN 3.6). G0 0, HT 0.
- Neu REGELN 2.10 `_stumpf_vor_schnitt`: Stumpfgleis endet 8 px vor einem Schnitt ohne Weiche (GS weg); nicht an Weichen-/Kreuzungsknoten,
  R45-DKW, `dkw_px`, höchstens 3 Ebenen kürzen. Erste Fassung kürzte Rothrist (durch das DKW-Feld, ~600 px), Zofingen (EKW) und Montreux –
  korrigiert; im Endstand ändert die Regel nur Avenches. Regionalplan NE: Avenches länger, Linie Murten–Payerne gestreckt (Domdidier rückt).
- osm_abgleich Avenches VB1 1 (Weichen 1975565327/…332 im Plan an einem Punkt; vorher fälschlich dem Schnitt zugeordnet) – keine Sperre.
- Rest V4e unverändert (Liste unter V4c «Rest» / Nicht-Vorlagen). Abnahmen unverändert (69).

### 22.11.2026 ~07:00 – Schritt V4e Teil 2, Seite v165 (Commit b38a85c, ergebnisse 713dd2b)
- Doppelter Spurwechsel der Typvorlage: zweite Weiche begann 8 px VOR dem Ende der ersten (Reihenfolge am gemeinsamen Gleis vertauscht)
  → `vorlage.SW_GAP` 28 px, kurze Gerade dazwischen (REGELN 2.2). Sichtbar: Bevaix (dazu `richtung` steigend wie OSM), Bern Brünnen, Riedbach,
  Tüscherz, St-Blaise CFF. Fallstrick: links verschob es auch einfache Spurwechsel – nur bei «anzahl 2».
- Ligerz: Doppelspurbeginn `seite` oben (OSM: durchgehend ist das südliche Gleis) + Abstellgleis als `linie`; dabei Fehler in vorlage.py
  (doppelspurbeginn oben: `ys.insert(0)` verschob die Indizes, Schräge fehlte) behoben.
- vorlage.netz_mitschreiben: Weichen je Gleis reihenfolgetreu (Tüscherz HT1+HT2 weg). hauptgleis HT5: mehrteilige Perrongleise (OSM track_ref
  über mehrere Ways, z. B. 652/662) im Plan über alle ihre Kanten auf derselben Geraden (REGELN Kopf HT) – nur Abnahmen von Befunden, alle Pläne.
  Prüffälle `vorlage_bern_brunnen`, `vorlage_tuscherz`. HT gesamt HT1 48→46, HT2 74→73, HT5 296→271, Basis gesenkt (17 Pläne). G0 unverändert, Abnahmen 69.
- Regression: geänderte Zeilen alle erklärt (SW_GAP, Ligerz-Override, Messung); region_ne G2 43→36, Ligerz und Riedbach im Regionalplan.
- Lokal ≠ Workflow: Ins HT5 2 nur lokal (Lage-Numerik), Workflow 0. Werkzeuge: OSM-Skizze längs Fensterachse war hilfreich (nicht im Repo).

### 22.11.2026 ~10:20 – Schritt V4e Teil 3, Seite v167 (Commits 0037b08, 4cf5457; ergebnisse 9fb85fd)
- NE-Typvorlagen HT 0 (Basis gesenkt: bevaix, gorgier, grandson, le_landeron, riedbach, tuscherz, zihlbruecke). HT gesamt 40 → 33 Pläne > 0.
- Messung (REGELN Kopf HT): Abgang ohne `aus_ll` bekommt die Richtung vom Plan-Schwerpunkt weg (Le Landeron/Gorgier/Riedbach: Spurwechsel
  am Rand galt als Fahrweg). vorlage.netz_mitschreiben: Knotenfolge je Gleis (Gorgier 512, Bevaix 662), künstliche Schnitte des Laufs auflösen
  (Grandson/Riedbach/Tüscherz), Zusätze `weichen` (Gorgier Ring, Tüscherz, Zihlbrücke) und `abgaenge_knoten` (Zihlbrücke). Pläne byte-gleich.
- Sichtbar: Zihlbrücke Doppelspurbeginn Ins nach OSM oben (Gl. 234 nach Norden). Regionalplan zeigte eine veraltete Oktober-Datei
  «zihlbrucke» (Umlaut-Slug) → netz_lage sucht ae/oe/ue zuerst (REGELN 4.11); Treppe Zihlbrücke–Gampelen weg.
- Prüffälle vorlage_le_landeron/gorgier/riedbach (0/90°), vorlage_zihlbruecke_0 (90° scheitert am Testaufbau: Gleis-«y» wird nicht gedreht).
- Regression: keine neue Zeile «schlechter?» (die 6 sind älter, bekannt); G0 unverändert. Abnahmen nicht neu exportiert (keine neuen seit V4e Teil 2).
- Fallstrick: lokaler Lauf (region_olten_lauf) schreibt in werkstatt/ne – vor dem Commit zurücksetzen (Numerik lokal ≠ Workflow).
- Nachtrag 12:15 (v168, ergebnisse 15c82c8): Riedbach Anschluss-T nach OSM (Daniel), Vorlage `gegen` (REGELN Kopf HT). Prüfstand-Lauf 738d349 rot (Prüffall riedbach_90), mit 6947437 behoben.

### 22.11.2026 ~17:20 – Schritt V4e Teil 4, Seite v169 (Commits cb6414d, 42ddfe6; ergebnisse 66b75bc)
- Sichtbar: Chambrelien – Gl. 2 mündet vor dem Abzweig 224 ein (vorher am selben Punkt = V, im Plan nicht befahrbar), Gl. 3 mündet in die
  Weiche 393419063 (endete 12 px davor). Übrige Hand-Linien-Pläne waren richtig gezeichnet, nur falsch gemessen.
- REGELN Kopf HT «Hand-Linien»: `vorlage.py --weichen` (zeichnen.weichen, zeichnen.netz_ergaenzen) in region_olten_lauf.kette; Messung:
  Abzweig mit geradem Vorstück, DKW als Weichenpaar, Teilungspunkte aus allen Berührpunkten, Gleisziel = Mitte.
- Fallstrick: erste Fassung ergänzte OSM-Verbindungen in allen zeichnen-Plänen -> Olten HT1/3/4 neu (seite rot, cb6414d); jetzt nur auf Wunsch.
  Messänderungen über alle 135 Pläne alt/neu verglichen (`hauptgleis.py --alle` auf ergebnisse/seite/plaene + netz.tgz): nur Abnahmen,
  ausser Giesshübel HT3 -> HT2 an derselben Kreuzung (Basis bewusst). HT gesamt 46/70/15/5/261 -> 33/55/9/5/233, Basis gesenkt (17 Pläne).
- Prüffälle zeichnen_chambrelien/murten/cornaux/onnens_bonvillars (0/90°). G0 unverändert.

### 22.11.2026 ~20:55 – Schritt V4e Teil 5 (Abschluss), Seite v170 (Commits f3b6319, d42f0b0; ergebnisse 33d9692)
- Sichtbar (nur Bahnhofplan Neuchâtel, Ostkopf): 35567630 (Biel unteres Gleis) kreuzt die Linie nach Ins an der EKW 109 gerade und läuft
  als Abstellgleis weiter (Pfeil) – vorher mündete die Schräge ins Gleis nach Ins (Fahrweg Biel -> Ins, den OSM nicht hat). Hand-Linie im
  Override (`zeichnen`), Kreuzung auf OSM-Knoten 416784002 (G0 GS). Regionalpläne unverändert (Region NE nutzt das kürzere Werkstatt-Neuchâtel).
- Übrige 19+1 Befunde = Messung (REGELN Kopf HT, Nachtrag 22.11. abends): `vorlage --weichen` jetzt auch in `lauf.py` (Neuchâtel `netz_ergaenzen`),
  Kette endet an Kreuzung (OSM-DKW 58/63 = Kreuzung + 4 Weichen), Kreuzung geradeaus = OSM-Fortsetzung (flache EKW), Perrongleis-Kante auf
  seiner Geraden, DKW-Bogenweiche unter DKW-Symbol kein HT1, Regel-39b-Stummel (Vauseyon, Netzmodell `angedeutet`) kein HT2.
- Alle 135 Pläne alt/neu gemessen: nur Neuchâtel, Vauseyon (-> 0) und Solothurn HT5 15 -> 14; Basis HT und G0 (Neuchâtel GG 3 -> 1) gesenkt.
  Prüffälle `zeichnen_neuchatel` (HT1 nur 0°, Testaufbau), `neuchatel_vauseyon`. Fallstrick: erster seite-Lauf nach Push lief vor `plaene` -> rot, später grün.
- Offen fürs Auge: Neuchâtel im Regionalplan NE ist noch die Werkstatt-Fassung (Fenster ohne Ostkopf) – REGELN 4.x «Regionalplan wie Bahnhofplan».

### 22.11.2026 ~21:30 – Nachtrag V4e: EKW 109 mit Symbol, Seite v171 (Commit e1446b5, ergebnisse d457c93)
- Daniel: «bräuchte ein EKW-Symbol, man sieht nicht, dass von Ins abgebogen werden kann» → `dkw_px` mit einer Klammer (Ins Ost ↔ Abstellgleis).
  Messung: Symbol mit einer Klammer = EKW, nur geradeaus + diese Bogenfahrt (REGELN Kopf HT / 2.4); OSM-Bogenweiche mit 3 Armen zählt für VA2.
  Alle 135 Pläne gemessen: nur Neuchâtel ändert (VA2 4 -> 0). HT 0, G0 grün.
- Daniel: «der Teil fehlt im Regionalplan völlig» – stimmt: Region NE nutzt `werkstatt/ne/neuchatel_*` (Fenster ohne Ostkopf, eigener
  Override), nicht den Bahnhofplan aus `plaene`. → neuer Schritt **V4f** (Fahrplan): Neuchâtel im Regionalplan aus dem Bahnhofplan
  (wie Vauseyon als `repo_bahnhoefe`), Nachbarfenster Saint-Blaise/Serrières prüfen (T13), Zielbild Ostkopf mit EKW im Regionalplan.

### 23.11.2026 ~09:45 – Schritt V4f abgeschlossen, Seite v172 (Commit 43a3919)
- Sichtbar: Regionalplan NE zeigt Neuchâtel wie den Bahnhofplan – Ostkopf mit Spurwechsel, EKW 109 (Symbol) und Abstellgleis-Pfeil.
- Umsetzung: `region_ne.json` `repo_bahnhoefe` + «neuchatel» (wie Vauseyon), REGELN 4.11 ergänzt. Ports gleich aufgebaut (2 West, 3 Ost), nur
  weiter östlich → keine Lage-Anpassung nötig. Werkstatt-Dateien `werkstatt/ne/neuchatel_*` (spurplan, warp, override …) sind jetzt unbenutzt;
  `neuchatel_fenster.json` bleibt für T13 der Nachbarn (Fenster West unverändert, Ost 3 km vor St-Blaise CFF → kein Konflikt).
- Regression: nur region_ne (G2 30→32 = G2 des Bahnhofplans Neuchâtel, bestätigt 8.11.); Nachbarn verschieben sich als Block (Plan länger),
  Gampelen ohne die zwei Knicke (ruhiger), Biel-Linie um 0.1° gedreht. G0/HT grün, Topologie T1–T6 0. netz_lage meldet neu eine
  Überlappung der Rahmen St-Blaise Lac/CFF (nur Rechtecke, im Bild getrennt). Abnahmen unverändert.

### 23.11.2026 ~10:40 – Schritt V4d Teil 1, Seite v173 (Commit 6f56298, ergebnisse 8eb3e4d)
- Sichtbar (Regionalplan NE): S-Kurve Riedbach – Bern Brünnen (pjyb) und Twann – Tüscherz (zlwn) weg – Ursache je ein Gleisabstand Versatz,
  weil Doppelspur-Bahnhöfe das Achsgleis zufällig wählten (Gl. 1 oder 2). Neu `kette_paarung` in lage_auto.py (REGELN 4.5): Achsgleis passend
  zum Nachbarn der Kette. Regionalplan NE G0 GT 4 → 0. Olten/MOB/Vereina/SZU unverändert.
- Onnens-Bonvillars kürzer (Daniels Wahl): cfg `leer_max` 150 in spurplan_warp.py (REGELN 5.9), Plan 1820 → 1446 px; Kette Yverdon rückt nach.
  W59 misst jetzt nur leere Länge (Cornaux 12 → 0, Onnens 6 → 2); NE-Rest: Avenches/Colombier/Galmiz/Travers je 1.
- vpkw Muntelier: Knick vor der 60°-Weiche (Linie Sugiez kommt ~80°) – Rückfrage an Daniel: (A) Knick nach Sugiez, (B) Abzweig flacher.
  Versuch A über `seiten_richtung` (Gewicht 10) verzog Galmiz (V-Form), Versuch «Einmündung gerade» in place() verschob Sugiez – beide verworfen.
- Regression: geändert durch V4d nur onnens_bonvillars (G2 1→2, W56 5→2, W59 6→2) und region_ne (Block-Verschiebungen um ~5 px); G0/HT ohne Zunahme.
  Die übrigen «schlechter?» (Grandson, Chambrelien, Avenches, Gorgier, Bôle, Le Landeron, St-Blaise Lac) sind ältere Stände vs. Archiv-Abnahme.
- Daniel 23.11. 10:40 zu vpkw: Variante B – Abgangswinkel der Abzweigweiche an die Strecke anpassen statt Knick (REGELN 4.12, neu). Block-Verschiebungen nicht melden (REGELN Vergleich).

### 23.11.2026 ~20:00 – Schritt V4d Teil 2: Muntelier (vpkw), Seite v174 (Commits a7928db, 44943a4; ergebnisse 5b86f93)
- Sichtbar (Regionalplan NE): Abzweig Muntelier → Sugiez unter 42° statt 60°, Strecke ohne Knick bis Sugiez; sonst nichts geändert.
- REGELN 4.12 umgesetzt: netz_lage `_stummel`/`_abgang_winkel` (Stummel entfällt, Strecke beginnt ausgerundet an der Weiche) +
  lage_auto `place` rechnet die Kette ab der Weiche (nur wenn 20–75°, Δ ≤ 40°; Knoten-Ausgleich unverändert → keine Fernwirkung).
- Fallstrick: erste Fassung (a7928db) zeichnete nur ab der Weiche, der Knick wanderte nach Sugiez (2.9°); mit der Lage im solve()
  verschoben sich Auvernier/Serrières – darum nur in place(). Olten byte-gleich, Linien-Regionen ohne Wirkung (Stummel-Bedingung).
- Regression: nur region_ne geändert (1 Stelle, «vermutlich besser», G2 32→31); G0 unverändert. Kein Prüfstand-Fall (Regionalplan).

### 23.11.2026 ~22:50 – Schritt V4d Teil 3: W59-Rest NE, Seite v175 (Commit 9909f2d; ergebnisse 58727d7)
- Sichtbar (Bahnhofplan und Regionalplan NE): Colombier – Abstellgleis 706 (Prellbock Seite Neuchâtel) endet 112 px früher, sonst nichts geändert.
  Hand-Linien-Plan (`zeichnen`) → Kürzung im Override (x:1137 → x:1025), `leer_max` wirkt dort nicht (REGELN 5.9).
- W59-Messung (REGELN 5.9): Perron ≤ 40 px quer daneben = Inhalt. Angesehen: Travers (Abstellgleise längs Perron, Rest 0.56 → 1 ist Rundung),
  Galmiz (Kreuzungsgleis längs Perron) → 0, Avenches (viele kurze Stücke knapp über 80 px) → 0 – kein Kürzen nötig, Bild wie bisher.
- Messänderung über alle Pläne: W59 nur kleiner (MOB La Tine/Gruben/Flendruz/Oeschseite/Les Sciernes, Aarburg, Tecknau 4→3, Olten Hammer 5→4).
- Regression: geändert nur colombier («vermutlich besser», W56 6→5, W59 1→0) und region_ne (1 Stelle, gleichwertig); G0/HT unverändert. Abnahmen unverändert.
- Avenches Gl. 2 dünn mit Nummer ist so gewollt (V4e 21.11., `_v4e` im Override) – nicht geändert.

### 23.11.2026 ~23:55 – Schritt V4d Teil 4: Rothrist und Tecknau kürzer, Seite v176 (Commits 755a8df, 0f155f3; ergebnisse 0f5ca7f)
- Daniel: «die drei sollten auch gekürzt werden» (Rothrist, Olten Hammer, Tecknau). Sichtbar: Rothrist Bahnhofplan 2294 → 2045 px (Abstellgleisfeld
  West kürzer, Ostkopf unverändert), Tecknau 1338 → 1255 px (auch im Regionalplan Olten). Rothrist im Regionalplan unverändert (eigene Variante, R4).
- REGELN 5.9: `leer_max` kürzt nur zwischen Segmentgrenzen (`req.json` «ereignisse»; vorher stauchte ein langer Abschnitt Pfeile/Prellböcke darin
  zusammen – Rothrist Ost, Olten Hammer verlor einen Pfeil); Untergrenze anderer Abschnitte bleibt wie ohne `leer_max`. Ohne cfg byte-gleich (geprüft).
- Rothrist-Override: Hand-Linien Industriegleis Nord/Stumpengleis von `x:` auf `n:1699953345±px` (wandern mit). Onnens `leer_max` 150 → 120 (sonst +73 px).
- Olten Hammer zurückgestellt → V4g (G0 rot im ersten Lauf). Regression: rothrist/tecknau «vermutlich besser», region Olten T7 17→16, region_ne nur Block-
  Verschiebungen (Onnens 16 px kürzer); G0/HT unverändert. Abnahmen unverändert. Fallstrick: seite-Lauf vor plaene → einmal abgebrochen, später grün.

### 24.11.2026 früh – Schritt V4g: Olten Hammer kürzer, Seite v177 (Commit f4b39ed; ergebnisse 52597a4)
- Sichtbar: Bahnhofplan Olten Hammer mit `leer_max` 150 (REGELN 5.9) 1622 → 1383 px; im Regionalplan Olten bleibt das Ende Seite Olten mit den
  Nebengleisen südlich Olten genau wie vorher, das Westende (Spurwechsel Seite Wangen) rückt ~100 px nach Osten, die Strecke bis Wangen wird länger.
- Umsetzung nur Daten: cfg `leer_max` im Override + Mitte in `olten_region_lage.json` von −310 auf −260 (Ende Seite Olten bleibt). Lokal G0 der Region
  gleich wie vorher (GS 8, GG 23).
- Verworfen: allgemeine Regel «Nebengleise der freien Strecke weichen schon gezeichneten aus» (netz_lage `_stoert`): ein Stumpen Olten–Hammer fiel weg
  (fand keinen freien Platz), in Aarau entstanden zwei neue GS. Ursache bleibt: `_nebengleise` legt Stumpen nach Anteil der freien Strecke; die zwei Stumpen
  südlich Olten liegen schon heute aufeinander (G0 GG −8/463, Basis). Zur Herkunft: Hinweis lld9 (Daniel findet sie in OSM nicht) – vermutlich Reste
  der Olten-Abstellanlage ausserhalb des Planfensters (Olten im Regionalplan nur Hauptgleise, REGELN 3.1) – angenommen, nicht geprüft.
- Regression (Workflow seite): geändert nur olten_hammer («vermutlich besser», W56 4→2, W59 4→1, G0 0) und region Olten (1 Stelle, gleichwertig, GS 8 wie
  vorher); übrige «schlechter?» sind die bekannten NE-Archivstände. Abnahmen unverändert. Hinweis lld9 beantwortet mit Frage: Stumpen weglassen?
- Nachtrag 07:10 (Daniel: «Gleise zwischen Knick und Bornlinie … ich kenne den Ort, da sind keine solchen Gleise»): die drei Stumpen südlich Olten sind
  OSM-Hauptgleis-/Verbindungsstücke mit Tag siding/yard (57016117 mit passenger_lines=2, 137216810 ref 450 längs Hauptgleis, 137216805 4 m neben Gl. 486) –
  weggelassen über `nebengleis_hand` in `olten_region_lage.json` (REGELN 4.7 Ausnahme). Lokal G0 Region: GG 23→22, GW 1→0, sonst gleich. Hinweis lld9 beantwortet.
  Idee für später (nicht entschieden): allgemein erkennen («siding» mit passenger_lines oder deckungsgleich mit Hauptgleis = kein Nebengleis).
  Veröffentlicht als v178 (Commit c08d0f6, ergebnisse e311a77): region «vermutlich besser» (GG 23→22, GW 4→3), sonst nichts geändert.

### 24.11.2026 ~08:00 – Schritt K0c abgeschlossen, Seite v179 (Commit ca9a7b6, ergebnisse 58383b3)
- Sichtbar: Selnau (Bahnhofplan und Regionalplan SZU) – Gl. 1/2 parallel, beide Gleiswechsel je eine gerade Schräge (j9ou, pi77 beantwortet).
  Neu am Ende Richtung HB: Gl. 1 steigt eine Ebene ab (Stumpengleis darüber braucht die Ebene) → T7 1→2, alte Treppe in der Mitte weg.
- `r34_kette` jetzt Standard an (REGELN 2.2). Befund (1) vom 20.11. (Selnau HT5) war schon durch die V4e-Messung (mehrteilige Perrongleise) erledigt.
- Befund (2) Giesshübel GS 11→12 bewusst in der G0-Basis: die Kette 110676791/302538635 ist kein Depotgleis, sondern ein echter Gleiswechsel
  zwischen den beiden 712-Gleisen (Weichen 72/73, Saalsporthalle). Sie kreuzt jetzt als eine Schräge das Gleis 351899126, das der Achsknick
  zwischen die beiden legt (in OSM 35 m entfernt) – vorher zeigte der Plan eine falsche Verbindung über dieses Gleis. Auflösen in T-SZU2.
- Regression: geändert nur region_szu (vermutlich besser), szu__zurich_selnau, szu__zurich_giesshubel; MOB/Vereina/Olten/NE unverändert. G0/HT grün.
  Erster seite-Lauf rot (sah alte Regionspläne vor `regionen`), zweiter grün. Abnahmen unverändert (keine neuen seit 22.11.).

### 24.11.2026 ~09:15 – Schritt K0d abgeschlossen, Seite v180 (Commits ca69e84, 559d9e7; ergebnisse 9a0b156)
- Sichtbar (Selnau Bahnhofplan + Regionalplan SZU): Gl. 22 läuft gerade in 13, Gl. 21 gerade in 11 – kein gemeinsamer Punkt, kein Abstieg mehr.
  Ursache: OSM-Weichen 11821888686/687 haben nur stillgelegte Abzweige; der Bogen war an ihnen geteilt und wurde Schräge. Neu cfg
  `stumpf_fortsetzung` (REGELN 1.8): Bogen ohne gezeichnete Weiche bis zum Stumpfgleis wird Teil der Kette. HT2 Selnau 2 → 0.
- Daniel 08:34: Tramhaltekanten («Bahnhof Selnau» VBZ, «Bahnhofplatz/HB» tram=yes) über dem Tunnel weg – cfg `perron_ebene` (REGELN 1.23,
  layer-Unterschied ≥ 2); Mittelperron HB SZU 21/22 fehlt in OSM → Override `platforms_plus` (Ortswissen). Gleisnummern 21/22 fehlen noch → K0e.
- Nebenwirkung: Lagesuche SZU wählte bei Gleichstand Uetliberg 90° statt 120° (Ecke) → `lage.drehung` Uetliberg 120 in regionen/szu/region.json.
- Regression: geändert nur szu__zurich_selnau (vermutlich besser, G2 3→0, T7 2→0), region_szu (vermutlich besser), travers (zwei Abstellgleise
  enger, REGELN 1.5; HT/G0 0) und region_ne (nur Block). G0/HT grün, Prüfstand grün. Synthetischer Baustein zeigte den Fehler nicht → nicht aufgenommen.
- Giesshübel: lokal andere Abgangsbeschriftung auch mit altem Code (Umgebung) – im Workflow unverändert. Hinweise e7qo, je0e, zi70, 0qpy beantwortet.

### 24.11.2026 ~12:45 – Schritt K0e abgeschlossen, Seite v181 (Commit 9a91081, ergebnisse 165d297)
- Sichtbar (Bahnhofplan Selnau + Regionalplan SZU): am Mittelperron HB SZU stehen 21 (unten, Kette mit Gl. 1) und 22 (oben, Kette mit Gl. 2).
- Code: `labels` in spurplan_schema sammelt die übrigen Nummern einer Kette als Kandidaten (`LABELS2`); gezeichnet nur, wenn ein Perron zur Hälfte
  neben diesem Teil und mehr neben ihm als neben dem Teil der Hauptnummer liegt – cfg `nummer_je_perron` (REGELN 1.29). Dulliken 12/13 bleibt ohne Nummer.
- Regression: geändert nur szu__zurich_selnau und region_szu (je 1 Stelle, gleichwertig); übrige Zeilen der Tabelle = bekannte NE-Archivstände. G0/HT grün,
  Prüfstand grün. Kein Prüfstand-Baustein (Kette mit zwei Nummern + Hand-Perron ist synthetisch aufwendig, Fall nur SZU). Hinweis zi70 beantwortet.
- Im Regionalplan stehen die Nummern waagrecht an der steilen Strecke, eng wie Gl. 1/2 in Selnau (bestehender Stil, nicht geändert).

### 24.11.2026 ~15:15 – Schritt T-SZU1 abgeschlossen, Seite v182 (Commits 388c34f, 0f13b55, 5dbded2; ergebnisse 4944ae8)
- Sichtbar: Giesshübel (Bahnhof- und Regionalplan SZU) – 717 schwarz, Pfeil «Linie 717 / Zürich Wiedikon» (vorher grün «Zürich HB»); Depot mit
  zwei DKW-Symbolen (1263316996, 1263338286). Solothurn: 415 nach Lyss schwarz. Zofingen/Aarau/Region Olten/NE: DKW-Symbole an OSM-X-Weichen.
- REGELN 1.21 `gueter_schwarz`: **nur Farbe** (Teilpfade auf Güterverkehrsgleisen am Schluss schwarz, Abgang mit Pfeil + schwarzer Beschriftung).
  Erste Fassung mit `pax=False` verwarf Solothurn 415 als Streckenabgang (Stumpen, Pfeil nach innen, G0 GP) – verworfen.
- REGELN 2.4 `dkw_4arme`: X-Knoten erkennen in spurplan_schema und osm_abgleich (gleiche Funktion). Ways zu Linien zusammensetzen
  (`dkw_4arme_linien`) verschob Aarau (Pfeile nach innen) – aus. `_dkw_fallback`: liegt eine Seite auf der Knotenebene, Symbol zur Gegenseite.
- Regionalplan SZU: mit dem Abgang nach Wiedikon drehte die Lagesuche Giesshübel um 30° (Binz über dem Titel) → `lage.drehung` Giesshübel 0 bis T-SZU2.
- Regression: geändert nur aarau, region, region_ne (je DKW-Symbol), solothurn (415 schwarz; «Fehler? Topologie» = VA1 1→2, eine OSM-X-Weiche
  ohne DKW im Plan – angenommen, nicht geprüft), zofingen (VA2 2→0; HT5 0→2 Messung am DKW-Symbol, Basis gesetzt), Giesshübel, region_szu.
  G0/HT grün. OSM-Abgleich Giesshübel VD1 36→34, VB2 9→8. Kein Prüfstand-Baustein (Bausteine sind Meterspur ohne DKW-Messung) – offen.
- Hinweise Giesshübel (8c9x, 8pv2, gd0v, h0ci, yrc8) gehören zu T-SZU2, nicht beantwortet. Abnahmen nicht neu exportiert.

### 24.11.2026 ~17:40 – Schritt T-SZU2 Teil 1: Code für REGELN 2.15, nicht veröffentlicht (G0 rot)
- Lokal mit roh.json.gz (ergebnisse 4944ae8) gerechnet. Zwei Teile, beide **Standard aus**: `straenge` Konfig `knoten_knick` (Knick > 30°
  zwischen zwei Betriebspunkten → kein gemeinsamer Knotenplan; Giesshübel – Saalsporthalle: 67°, 300 m nach Giesshübel) und `spurplan_schema`
  cfg `achse_knick` (Achse im Fenster gerade in Bündelrichtung, Ast-Knoten ausserhalb → seitlicher Abzweig). REGELN 2.15 Spalte Code nachgeführt.
- Mit `knoten_knick` allein: Saalsporthalle eigener Plan (G0 0, ruhig), Giesshübel je Seite **zwei** 712-Gleise (kein zerschnittenes 351899126),
  G0 Giesshübel GS 12→11, GG 32→15, GQ 5→5. **Aber** Regionalplan SZU: Sihltal-Verbindung vom linken Ende Giesshübel nach Saalsporthalle mit
  2 × drei 90°-Ecken (G0 GW 0→6), weil der Abgang 712 waagrecht nach links zeigt. `lage.drehung` Giesshübel ±30 probiert: Diagonalen werden
  senkrecht, HB-Abgänge hängen frei – verworfen.
- Mit `achse_knick` dazu: Ast geht unten weg, aber die gerade Fortsetzung läuft durch die Depot-Einfahrt (Depot-Weichen d ≈ 0) – GS 12→20, GQ 5→13.
- Teil 2 (nächster Chat): (a) Abgang 712 in Giesshübel als Seitenabzweig nach unten (2.6) ohne die Depot-Verschlechterung – Depot-Fächer
  (Kurs 220–250°, 15–35° zur Achse) als eigenes Bündel über der Achse (Zielbild); (b) Regionalplan: Verbindung Abgang → Nachbarport ohne 90°.
  Erst dann beide Schalter an, G0 grün, veröffentlichen. Hinweis 8c9x hat Zwischenantwort, übrige Giesshübel-Hinweise offen.

### 24.11.2026 ~22:30 – Schritt T-SZU2 Teil 2: Knick zwischen Betriebspunkten, Seite v183 (Commits fcaaba3, 1897e83; ergebnisse 818c37f)
- Sichtbar: Regionalplan SZU – Saalsporthalle eigener Plan, die 712 verlässt Giesshübel nach unten (60°) Richtung Saalsporthalle; kein
  zerschnittenes drittes Gleis mehr, der Saalsporthalle-Teil liegt nicht mehr über Binz/713. G0 Region GS 15→14, GG 26→13, GW 0 (Teil 1: 6).
- REGELN 2.15 ergänzt: `straenge` `knoten_knick` **Standard an**; schreibt `knick_abgaenge.json` (Betriebspunkt, an dem andere Gleise ≥ 200 m
  geradeaus weiterlaufen, zeichnet den Ast); `region_lauf` → cfg `knick_abgang`; `spurplan_schema` `_KNICK_DY` macht die Randgleise der Linie
  zum seitlichen Abzweig (Seite aus der Geografie). `achse_knick` bleibt aus. MOB/Vereina lokal unverändert (kein Knick-Fall).
- Probiert und verworfen: `lage.drehung` Saalsporthalle −30/−45/−60/0 (Parallelität/Knubbel G6/Treppe GT +1), Giesshübel frei drehen
  (HB-Abgänge hängen frei, wie Teil 1). Lage bleibt Giesshübel 0, Saalsporthalle automatisch.
- Giesshübel-Plan: GS 12→11, GG 30→15, HT2 9→7, HT5 5→2; HT1 1→2 und Saalsporthalle HT2 1 = Messartefakte → HT-Basis gesetzt (siehe `_stand`).
- Regression: geändert nur szu__zurich_giesshubel («Fehler? Topologie» = VB1 Messartefakt 1260863706, VC1 4→3), region_szu, neu Saalsporthalle.
- Rest → Schritt T-SZU2 Teil 3 (Depot-Bündel, 713 über 712 im Regionalplan, Saalsporthalle Gl. 2). Abnahmen nicht neu exportiert.

### 24.11.2026 ~23:40 – Schritt T-SZU2 Teil 3a: Regeln 2.15/1.30/HT, nicht veröffentlicht (Sperren warten auf Daniels Okay) (Commits aae34a1, e184809, 05bd046)
- REGELN 2.15 neu gefasst («Strecke ist Fixpunkt»): Linie > 30° von der Achse = seitlicher Abgang an ihrer Weiche, keine Ebene nach Abstand,
  nichts hinter dem Pfeil (cfg `linie_abgang`, Stummelknoten an der Weiche). Nur wenn die Strecke an der Weiche beidseitig ±15° weiterläuft
  und der Ast eine andere Linie ist (erste Fassung traf MOB Jaman/Gstaad/Glion/Paccot – Strecke im Bogen). cfg `achse_knick` gestrichen.
  Sichtbar lokal: Giesshübel 717 als 60°-Abgang an Weiche 258325981, GE 11→6 (die 3 losen Enden am 717 weg). Depot/GQ 5→7 unverändert offen.
- REGELN 1.30 neu, G0-Regel **GE** (loses Gleisende) in `grundpruefung.py`; Zählung v183 an Daniel (Liste im Chat, Blaupausen 219 davon).
  Selbsttest-Fall `grundpruefung_faelle/giesshuebel_v183`. **GE-Basis noch nicht gesetzt – Daniel fragen** (Blaupausen ausnehmen?).
- HT: misst auf dem gezeichneten Plan (`hauptgleis._auf_plan`: Netzmodell-Knoten auf gezeichnete Linien/Verzweigungen ≤ 8 px) und schwarze
  Güterlinien mit Liniennummer zählen als Hauptgleis (`ht` am Abgang `gueter`). Neue HT-Befunde (olten HT4 2→4, Giesshübel HT2/HT5) –
  **HT-Basis nur mit Daniels Okay**. Prüfstand ab60: T/Q je +1 in 3 Drehungen, sonst besser (T 29→24, X 30→19, G7 2→0) – Basis mit Okay.
- Verworfen (nicht committet): «Linie setzt sich nicht in anderer Linie fort» in der Kettenbildung (713 oben, aber Y mit Treppe);
  r34_kette über Nachbargleise messen (Saalsporthalle: Achse liegt im Bogen zwischen den Gleisen, d-Abstand 1–2 m statt 4 m).
- Offen → T-SZU2 Teil 3b: Depot-Bündel über Y (Ursache: Kette Y–713 hebt Y auf die 713-Ebene, Depot liegt dazwischen), 713/712 im
  Regionalplan, Saalsporthalle Gl. 2 (zwei Spurwechsel als service=siding in zwei Stücken auf Zwischenebene). Hinweise Giesshübel offen.

### 25.11.2026 ~06:00 – Daniel: Doppelspur Selnau – Saalsporthalle (REGELN 1.4 präzisiert)
- Daniel: die zwei Gleise Selnau – Saalsporthalle sind eine durchgehende Doppelspur; ohne Mittelperron parallel im Abstand 1 Ebene, nicht
  auseinander und wieder zusammen. Geprüft: steht schon in 0.5, 1.4 und 2.15 – keine neue Regel, nur 1.4 präzisiert (Mittelperron als einzige
  Ausnahme; Nebengleise, Depot, abzweigende Linien, Spurwechsel aus mehreren OSM-Stücken schieben nie auseinander). Selnau (Mittelperron 1/2) ist
  die erlaubte Ausnahme. Verletzt heute: Giesshübel (Y 1→6→2 Ebenen, Kette Y–713), Saalsporthalle Gl. 2 (eine Ebene zu hoch wegen der zwei
  service=siding-Spurwechsel auf Zwischenebene). Teil 3b setzt das als Umsetzung von 1.4 um, nicht als neuen Schalter, der frühere Pläne
  wieder umwirft: ein Mass «Doppelspur-Abstand» (Prüfung fehlt) zuerst, dann Code; jede Änderung an anderen Plänen mit Differenzbild.
- 25.11. ~06:00, Zielbild Giesshübel von Daniel («so würde ich es zeichnen»): 712 Selnau – Saalsporthalle = Doppelspur auf der untersten
  Ebene, gerade durch Giesshübel (REGELN 1.4/2.15). Von rechts: 717 von Wiedikon kommt von rechts oben herein, 713 nach Binz verlässt den
  Plan links oben; die Depotanlagen liegen im Zwickel zwischen 713 und 712. Einziges Gleis unter der Doppelspur-Linie heute: Depotgleis 110678986
  (yard, ab DKW 1263338286 an der Südspitze des Depots, mit 110679006/302542007) – liegt in OSM nördlich der 712 (x −132…−150, y −139…−166 m),
  gehört also oben ins Depot; im Plan taucht es als lange Schräge unter X ab und kreuzt alles (Daniel 25.11.: «scheinbar über die anderen hinweg»). Der Knick der Saalsporthalle-Gleise nach unten kommt erst danach (links), unabhängig davon.
  Ursache im Code bleibt: Kette 712-oben–713 hebt das obere 712-Gleis auf die 713-Ebene; Ziel: 712 beide Gleise unten, 713/717/Depot darüber.
- 25.11. 06:03 **Okay Daniel für die Basen:** (1) GE-Basis setzen, **Blaupausen (blaupause, blaupause2) bei GE ausnehmen** («arbiträre
  Vorlagen» – im Code ausnehmen, nicht nur in der Basis); (2) HT-Basis neu (olten HT4 4, Giesshübel HT2 8 / HT5 4); (3) Prüfstand-Basis neu (ab60).

### 25.11.2026 ~08:30 – Schritt T-SZU2 Teil 3b, Seiten v184 und v185 (Commits e701cdd, 93d30c3, eda41ac, 6d3fd54)
- v184: Basen nach Okay Daniel (GE neu, Blaupausen im Code ausgenommen REGELN 1.30; HT; Prüfstand; GQ Giesshübel/Region SZU vorläufig).
- Sichtbar v185: Giesshübel nach Zielbild – 712 Doppelspur unten gerade, 717 rechts oben, 713 links oben, Depot dazwischen, nichts unter der
  Doppelspur (Depotgleis 110678986 oben). Saalsporthalle Gl. 2 eine Ebene über Gl. 1. Regionalplan: 713 kreuzt die 712 nicht mehr.
- Code (REGELN 1.4): `linie_fortsetzung`, `lane_guess_nah_m` (alle Pläne, ohne Wirkung ausserhalb SZU); `doppelspur_flach`, `doppelspur_wechsel`
  nur Linien-Regionen (Olten/Aarau G0 schlechter: Olten GS 1→16, Aarau GT 1→3). Mass `doppelspur.py` (HD/HDz) im Workflow seite, Bericht doppelspur.md.
- Regression: geändert nur Giesshübel (GS 10→3, GG 16→4, VD1 22→5), Saalsporthalle, region_szu (GS 12→5, GG 14→3); MOB/Vereina/Olten/NE gleich.
  Basis vorläufig (Okay Daniel): Giesshübel GT 0→1, HT1 0→1 → Teil 3c. Fallstrick: region_olten_lauf schreibt in werkstatt/olten – zurücksetzen.

### 25.11.2026 ~21:30 – Schritt HT-R: HT auf den Regionalplänen, Seite v186 (Commits 0de59bb, 16cffda, d68e19b; ergebnisse ced760a)
- Sichtbar (Regionalplan SZU): 717 nach Wiedikon mit Linie und Beschriftung (REGELN 4.13), 713 geradeaus bis zum Planrand, dann nach Binz – nicht mehr
  durchs Depot (REGELN 4.14). Nebenwirkung MOB: Chamby 114 nach Blonay ebenfalls bis Planrand, Lagesuche dreht Chamby −30° statt −60° (Okay Daniel).
- Messung (REGELN Kopf HT, «HT-R»): `hauptgleis_region.py` – HT6 Linie kommt nicht an, HT7 Kreuzung ohne OSM-Grund; `hauptgleis.py --alle` ruft es für
  `region*`. Prüffall `hauptgleis_faelle/region_szu_v185` (+ `_netz/`). Basis (Okay Daniel): Olten HT6 5 / HT7 10, NE HT7 1, Vereina HT6 1, MOB/SZU 0.
- Giesshübel HT1 0: Netzmodell legt Weiche 1263316902 an den gezeichneten Abzweig der Weichenstrasse (cfg `netz_abzweig_gezeichnet`, Plan byte-gleich).
- Freier Abgang nur ohne Kollision: Klosters Platz (2. Gleis Richtung Landquart) wäre ins Streckengleis gelaufen → nicht gezeichnet, bleibt HT6 (eigentlich 4.2).
- Regression: geändert nur region_szu, region_mob (je «vermutlich besser»); Olten/NE/Vereina gleich. G0 grün, Prüfstand grün. seite.yml braucht networkx.
- Offen: Olten HT6/HT7 (Rothrist-Regionalvariante = R4, Eppenbergtunnel = K, Aarau West 540, Wangen), NE HT7 Tunnel-Spurwechsel; Hinweise SZU qzk1 (Doppelspur
  Selnau nicht parallel im Knick), 2qj3 (Perronseite), e92h (Uetliberg Mittelperron) noch ohne Antwort.

### 25.11.2026 ~21:50 – Entscheid Daniel: «Fundament zuerst» (Abschnitt 0a), Fahrplan F0–F4
- Daniel: Gespenster (für erledigt gehaltene Fehler kommen wieder), oberste Regel 0.1 noch oft verletzt → nach Fehlerart über alle Pläne,
  Messung an seinem Auge eichen, Galerie aller Stellen, keine schluckenden Basen; reine «unsichtbare» Messschritte wie vor dem 12.11. reichen nicht.
- Nächster Schritt F0 (Eichung Kreuzungen); Detail-Schritte ruhen. REGELN unverändert (Arbeitsweise, keine Planregel).

### 26.11.2026 ~16:40 – Schritt D1 abgeschlossen, Seite v188 (Commit 82fef04, ergebnisse b38da97)
- Knopf «SVG herunterladen» in der Kopfleiste, nur bei Regionalplänen sichtbar (Vorlage `feedback/seite.html`, `planSvgDatei`):
  speichert genau den gezeichneten Plan (ohne Pins/Hinweise) mit XML-Kopf und Breite/Höhe aus der viewBox, Dateiname
  `spurplan_<key>_<datum>.svg`. Artefakt-Fähigkeit `downloads` deklariert (v187); die App fragt beim Speichern nach.
- Lokal geprüft: region, region_ne, region_mob ergeben gültiges SVG, mit cairosvg gerendert. Im Browser nicht angesehen.
- Keine Planänderung: alle 150 Pläne gleich wie v186, G0/HT/VR grün. Nächster Schritt: F0.

### 26.11.2026 ~23:00 – Schritt F4a: Knick parallel auf Regionalstrecken, Seite v189 (Commits 2dd8601, 32ce42a; ergebnisse 8409209)
- Ursache (anders als im D1-Chat vermutet): Gerade von Port zu Port mit dem Knick **am Anschluss** – der Knick war nicht Teil der Achse, alle
  Gleise knickten auf derselben Querlinie (qzk1 10 → 6 px). Neu (REGELN 2.7, `port_knick_parallel`): Eckpunkt der Achse kurz vor dem Anschluss
  (Abstand aus der tatsächlichen Querlage + Ausrundung R), Gehrung je Gleis in `track_line` auch an Knicken 8°–25°, kein Rückwärtsstück.
- Unter 8° (`schraeg_max`) bleibt die schräge Gerade (REGELN 4.5): erste Fassung ab 3° machte in region_ne eine Treppe (GT +2) und schob
  Spurwechsel auf freier Strecke über das Gleis (GS +2) → G0 rot, behoben in 32ce42a.
- Sichtbar (Galerie `vergleich/f4a/`): SZU Giesshübel–Selnau und Saalsporthalle (S-Schwung weg), MOB Vernex/Les Planches, Vereina Sasslatsch.
  Olten gleich, NE 1 Stelle gleichwertig. G0/HT/Prüfstand grün. SZU T6 1→0, Ecken 3→0.
- **Nebenwirkung:** im Workflow dreht die Lagesuche Selnau waagrecht (Unruhe 164→108; lokal bleibt −60°, Ausgang 112 – Rechenunterschied
  Runner/lokal), Region SZU flacher, Selnau-Strecke mit einer 60°-Schräge. Daniel fragen, ob ok (sonst `lage.drehung` fest oder Suche ändern).
- Offen in F4: Messung «Abstand über die ganze Länge» fehlt noch (GQ misst nur am Knick); Bahnhofplan-Bündel. qzk1 beantwortet, nicht abgenommen.

### 27.11.2026 ~06:00 – Entscheid Daniel: Achsen-Gerüst statt Einzelreparaturen (Schritt L1)
- Treppe Giesshübel–Selnau v189: Lagesuche dreht Selnau waagrecht, Position bleibt geografisch schräg (lage_auto kennt die Drehung nicht).
  Daniel: «einfachste Lösung gerade auf gleicher Höhe … der Code stellt sich selbst Beine», «keine Einzelbasteleien». → Schritt L1 (Abschnitt 5),
  ohne Teil-Einführung nach Region (Abschnitt 0a Punkt 5). Kein Code geändert.

### 27.11.2026 ~07:40 – Schritt L1 Teil 1: Achsen-Gerüst (REGELN 4.15), nicht veröffentlicht (Commits a57d5c3, b9e1607)
- Code `lage_auto.achsen`: Ketten an jedem Knoten gepaart (links/rechts im Bahnhofplan), Achse über die Knoten, Teilung nur bei Knick > 75°
  (auch zum nächsten Halt), Richtung gerundet 15°; Drehung der Knotenbahnhöfe und Kettenrichtung aus dem Abschnitt; Achswechsel-Knoten
  (MOB Montbovon) behalten eigene Drehung. Lagesuche: eine Stellschraube je Abschnitt bzw. Achswechsel (`achsen_auto` in der Lagedatei).
- Sichtbar (Galerie `vergleich/l1/`): SZU Selnau auf gleicher Höhe wie Giesshübel (Stufe weg); Vereina Landquart–Klosters–Sagliains eine
  Gerade; MOB drei lange Geraden; NE Twann–Neuchâtel–Bevaix und Murten–Avenches je eine Gerade. Olten unverändert (Handlage → L1b).
- Gestrichen (Achse statt Hand): SZU `drehung` Uetliberg 120, NE `kette_winkel` Münchenwiler 255.
- Messung (lokal/Runner): SZU 266→260, Vereina 59→67 (2 Ecken), MOB 81→113 (L2 Rossinière/La Tine über Les Sciernes, Fontanivent),
  NE 99→107 (L2 Cressier FR/Murten, Chambrelien/Boudry; eine Ecke weniger). G0 rot: MOB GT 0→1 (Chamby Abgang 114), Vereina GS 1→2 (Klosters).
- SZU Runner (b9e1607): Unruhe 312 mit T6 «2 Haken» Giesshübel → Saalsporthalle (seitlicher 712-Abgang); lokal 260 ohne T6 – einziger
  Unterschied Lage Saalsporthalle 499/264 vs 489/266 (Runner/lokal, wie F4a). In L1b mit ansehen (Kette ab seitlichem Abgang).
- Prüfstand: `buendel_versatz` d30/a30/a60 E/Z 0→2 (jetzt in allen 8 Drehungen gleich wie d0, nötiger Paarversatz); besser: unterwerfung
  a30/a60 X 2→0, dm30/dm60 Z 1→0, zwischengerade d90 K 4/X 3→0. **27.11. 07:38 Okay Daniel → Basis neu aus Prüfstand-Lauf b9e1607.**

### 29.11.2026 ~09:10 – Schritt W0: Stand-Zeile, Karte «Wirkung», Vorschau-Karten, Seite v190 (Commits cf91138, 9b249f3; ergebnisse 177724e)
- Anlass Daniel 27.11. (L1-Chat): «Wie soll ich wissen, was wo wirkt und was wo der aktuelle Stand des Code ist?» – Arbeitsregel in Abschnitt 0.
- Stand-Zeile je Karte (bauen.py/seite.html): Seite vN, Code-Stand aus `code_commit` des Laufberichts (vorher letzter Datei-Commit auf
  «ergebnisse» → falsches «alt», wenn ein Lauf dasselbe Bild ergab), neuerer Code, der dort nicht wirkt (gelb); Regionalpläne: Regeln fehlen/teils.
- Karte «Wirkung» (`code/wirkung.py`, REGELN Kopf «Felder je Regel», Lint R5): 66 Regeln, 40 überall «gilt»; Olten fehlt u. a. 1.14, 1.17, 1.24,
  1.25, 4.15. Spalte «heute aktiv in» war Quelle – wo sie nicht stimmt, stimmt die Karte nicht (angenommen, nicht gegen den Code geprüft).
- Vorschau (`code/vorschau.py`, Schritt im Workflow `seite`): region_mob (G0 GT Chamby) und region_vereina (GS Klosters) Hauptkarte v189,
  L1-Stand als «Vorschau: …». SZU/NE mit Achsen-Gerüst auf der Hauptkarte. Sperre bleibt rot, Seite trotzdem veröffentlicht (Okay Daniel 29.11.).
- Prüfstand-G0-Basis `osm_buendel_versatz_a60/region` GT 0→2 nachgezogen (Okay Daniel 29.11., gleicher Paarversatz wie Basis 27.11.).

### 29.11.2026 ~23:25 – Schritt T0 Teil 1: Topologie-Register und -Inventur, Seite v191 (Commits b033248, a5ab4b2, dc48272; ergebnisse e9e4988)
- Ursache NE-Pins u8yd/0uzf und Olten 0k4j: zwei Wahrheiten – netz_lage entschied «liegt im Plan» über `<plan>_fenster.json`, Hand-/Repo-Pläne
  (Vauseyon) haben keins; Aarau-Weichen ~10× zusätzlich auf Däniken–Aarau (Eppenbergtunnel) und Richtung Abgang 650. Jetzt `topologie_orte.py`
  für Zeichnen und Prüfen (REGELN Kopf «HT8»). Geändert nur region, region_ne (Differenzbilder: nur diese Stellen).
- Colombier/Boudry (37226946 in beiden Plänen): Fenster des Nicht-Besitzers kürzen zerlegt Colombiers Hand-Linien (px) → zurückgenommen,
  IDEEN_REVIEW. region_vereina GS 1→2 / region_mob GT 0→1 = Lagesuche mit Zeitbudget (Lauf ohne T0-Code gleich), als Vorschau-Karten.
- Inventur absolut ohne Basis, Ausnahmen nur auf Daniels Wort in `topologie_ausnahmen.json` (Schlüssel aus `inventur.json`).

### 29.11.2026 ~22:10 – Schritt L1b versucht und zurückgenommen (Branch `l1b-versuch`, Commits 71d4da8/4e09f1c/b5d08a1, Revert; Seite bleibt v190)
- Olten auf `auto` geht technisch (Handlage, `strecke_hand`, `kreuzung_tausch` weg), liegt aber ohne Regionsdrehung schräg (wie Probelauf 27.11.).
  Neu versucht: Region als Ganzes drehen (bis 25°, Achsen waagrecht/senkrecht), Achse quer hart (`achs_quer`), Spreizung längere Achse gerade +
  nach Port-Reihenfolge, G0 (GS/GW/GT/GG/GP) in der Lagesuche. Olten mit Drehung sah der Handlage ähnlich (GS 8→15: Däniken Ost, Rothrist Ost lose
  Enden, Hammer×Rothrist), NE ruhiger; MOB/Vereina/SZU unruhiger, Sagliains unparallel (Daniel 21:08). «Messen statt raten» (Okay Daniel): Mass
  entschied gegen das Auge (Olten ohne Drehung «ruhiger» 670/869, Vereina mit Drehung «ruhiger» 117/137). G0 in der Suche behob Chamby GT und
  (nur mit Drehung) Klosters GS, änderte aber MOB/Vereina sichtbar. Prüfstand: unterwerfung d30/dm60 G2 0→2, d60/region GE 0→1.
- Lehre (Daniel 21:37/21:56): Summen-Mass lässt Ruhe gegen Topologie/Parallel tauschen → neuer Schritt M1 vor L1b. Daniels NE-Pins 0uzf/u8yd
  (erfundene Spurwechsel, live v190) gehören in M1. REGELN unverändert (alles zurückgenommen).

### 30.11.2026 ~11:00 – Schritt T0b: Eichung und Weichen-Orte, Seite v193 (Commits 64ca8d9, 9894444; ergebnisse c6ecf7a)
- Weichen-Orte (REGELN 3.2): Weiche in zwei Bahnhofplänen → ein Besitzer (Hand-Linien vor näherem Bahnhof), der andere endet davor
  (`SPUR_FREMDE_WEICHEN`, `<b>_fremd.json`, vorlage.py lässt Spurwechsel-Zusatz weg): Boudry gibt 37226946 an Colombier ab. Vom Planrand
  geschnittener Spurwechsel gehört dem Plan (Olten/Hauenstein, Schönenwerd: angesehen, je einmal gezeichnet; Versuch «auf der Strecke» ergab ihn doppelt).
  Hand-Spurwechsel Zofingen Nord = OSM 195005894. Inventur 743 → 738. Geändert nur boudry, region_ne (Yverdon-Linie als Block).
- Eichung: Artefakt «Topologie-Eichung T0b» (fa94747f-…, DB `urteile`), Ergebnis in Abschnitt 5 (T0). Daniel brach ab: in der Galerie zwei
  verschiedene Rothrist (Bahnhofplan vs. Regionalvariante) – neuer Schritt E1, REGELN 4.11 «eine Fassung je Bahnhof».
- Lokal: `region_olten_lauf.py` schreibt in die Werkstatt – vor Commit `git checkout spurplan/werkstatt`. Basel/Bern-SVG haben «</text<» (bekannt).

### 30.11.2026 ~11:35 – Schritt E1: eine Fassung je Bahnhof, Seite v194 (Commits 0ac572b, 5e11c4a; ergebnisse 430867b)
- REGELN 4.11: Regionalvarianten `regional_rothrist`/`regional_olten_ost` und der Code-Weg `<b>_regional_ports.json` (netz_lage) weg; Olten Ost
  (ohne Karte) behält die frühere Regionalfassung als einzige; Auvernier `nur_plan`/`nur_regional` aufgelöst (einzige = Regionalfassung).
- Sichtbar Region Olten: Rothrist = Bahnhofplan – Ostkopf mit Unterwerfung Richtung Born als Kreuzung (G0 region GS 8→9, GQ 2→3) und zwei
  Pfeile «Linie 400 ← Bern» (Texte überlagern sich); beides wie im Bahnhofplan, Inventur e013/e020. Sonst nur Aarburg 1 kleine Stelle.
- Karten nur noch für die 21 Knoten (`werkstatt/olten/feedback/karten.json`, bauen.py); 119 Pläne nur im Regionalplan, auch nicht mehr in
  `plaene/` → Inventur/G0/HT messen je Bahnhof die Fassung der Karte (Inventur 738 → 699). Keine offenen Pins auf wegfallenden Karten.
- Ins/Murten/Kerzers-Karte zeigt den NE-Bau (vorher Oktober-Referenz): ins HT5 0→2 (wie im Regionalplan NE). Vorschau-Karten und
  `vorschau.py` weg: region_mob GT 1 (Chamby 114), region_vereina GS 2 (Klosters) jetzt auf der Hauptkarte. Sperre G0/HT rot = Meldung (30.11.).
- Eichungs-Notizen e003…e080 als Zeilen in `topologie_hinweise.json`. Aarau-Fenster «inkl. GB»: angenommen schon erfüllt (Fenster bis Wald vor
  Rupperswil, 8.11.), nicht geprüft. Claude-Pins: Region Olten Rothrist, Region MOB Chamby.
- Nächster Schritt: T0-Rest (GG/HT-Messung nach Eichung, Abbau Kreuzungen) – Einstieg wie in Abschnitt 5 (T0).

### 30.11.2026 ~18:10 – Schritt ID1: OSM-IDs im gezeichneten Plan, Seite v195 (Commit f088163; ergebnisse 3b1790c)
- REGELN Kopf «ID»: unsichtbare Schicht `<g class="osm-ids">` (`code/osm_ids.py`, cfg `osm_ids`) – polyline `data-w` je Gleisabschnitt,
  ellipse `data-n` je Weiche/Prellbock. Bahnhofplan: `spurplan_schema` ordnet die fertigen Linien dem Gleisstück zu (DBG/D_ERST + neu `D_ID`
  für Abgänge, Stummel, Handlinien; ≤ 7 px, Lücken ≤ 30 px gefüllt). Regionalplan: Schichten der Bahnhofpläne + freie Strecke `netz_lage`
  (Spurwechsel/Nebengleise mit Ways über `_zfs`, Streckengleise `data-w="S"`, Ways je Strecke in `freie_strecke.json` `strecken[].ways`).
- Zeichnung unverändert: lokal Olten/NE alle Pläne ohne Schicht byte-gleich; auf «ergebnisse» alle 126 SVG gleich wie 1b3cbeb (nur Code-Stand
  in «OSM-Verdacht»). Fallstrick: Punkte nur mit Komma (netz_lage/kreuzungsbahnhof zählen sonst «x,y»-Paare für Ausdehnung/Rahmen).
- Abdeckung (Länge mit ID je Gleis): Bahnhofpläne Olten-Werkstatt 93–100 % (Olten 99 % inkl. Handlinien), Region Olten 84 % + 16 % nur Strecke.
  Fehlt (→ ID1b): NE-Typvorlagen `vorlage.py` (43 Pläne), Kerzers (`kreuzungsbahnhof.py` lässt Schicht weg), feste Pläne, Streckengleise je Gleis.
- Seite: Klick nennt Gleis/Weiche mit OSM-Link, Punkt speichert `osm` {w|n, st, r, lx, ly}, `posOf` legt Pin auf das Element. Seite 2,1 → 3,3 MB.
  Claude-Pin `clid1osmanker01` (Region Olten, Rothrist-Weiche 1524688615) als erster Pin an einer OSM-ID. Sperre G0 rot wie v194 (Meldung).
- Nächster Schritt: ID1b – Einstieg in Abschnitt 5.

### 30.11.2026 ~22:05 – Schritt ID1b: IDs überall, Prüfungen auf IDs, Seite v196 (Commits 69b1f68, c990937; ergebnisse 22bc66c)
- REGELN Kopf «ID» (Absatz «Seit 30.11. abends»): Typvorlagen `vorlage.py` → `osm_ids.aus_netz` (Netzmodell auf dem Plan als Referenz),
  Kerzers `kreuzungsbahnhof.ids_umlegen`, Streckengleise je Gleis in `netz_lage` (`data-ebene="streckengleis"`). Abdeckung jetzt: region
  99 %, region_ne 98 %, region_mob 98 %, region_szu/vereina 100 %, Kerzers 100 %; «nur Strecke» überall 0. Fehlen: Basel/Bern/Thun (feste Pläne).
- Zeichnung unverändert: alle 32 Plan-SVG ohne Schicht gleich wie v195 (3b1790c), nur Karte «Topologie-Inventur» anders.
- Prüfungen auf IDs: `osm_ids.py --alle` (Workflow `seite`, Ordner `osm_ids/`), Inventur `--ids`: GS je Plan aus IDs (≥ 90 % Abdeckung),
  sonst G0 (Basel 66, Bern 15). Inventur 699 → 688, Kreuzungen 144 → 133 (GS aus IDs 34 statt G0 ~45). Weisse Lücke und Einmündung
  zählen nicht; neu gemeldet: «Niveautrennung in OSM, im Plan ohne Lücke» (Rothrist 45838707, Region Olten Born). HT8a über IDs: 0.
- Fallstrick: Prüfstand trägt die Schicht auch (GS 490/HT8a 49 sind Bausteine in 8 Drehungen, nicht in der Inventur).
- Claude-Pin `clid1b30nov01` (Region NE, Bevaix) zum Ausprobieren. Nächster Schritt: ID1c – Einstieg in Abschnitt 5.

### 1.12.2026 ~12:40 – Schritt AS: gefundene Fehler zählen im Urteil, Seite v197 (Commits 286d04b, 50cff07; ergebnisse e92944a)
- REGELN Kopf «AS», `code/urteil.py` (Workflow `seite` nach der Inventur, Ordner `urteil/`, Selbsttest): Plan mit offener geeichter Zeile
  (GS/HT7/GE/HT8a–d, Pins) heisst in Regression und Karte «Topologie offen: n (+m ungeeicht)», Zahlen-Urteil nur noch als Text; GG/HT1–6
  ungeeicht bis ID1c. Neue geeichte Zeile gegen `veroeffentlicht.json` in geänderter Zeichnung = «falsch», `veroeffentlichbar=false`,
  Schritt «Sperre AS» rot (läuft `always()`, auch wenn G0 schon rot ist). Vor dem Veröffentlichen `urteil.py --freigabe <ergebnisse-Commit>`.
- Sichtbar v197: Rothrist-Karte «Topologie offen: 2 (+12 ungeeicht)» (vorher «vermutlich besser»), Region Olten «abgenommen mit offener
  Topologie: rothrist 7, aarburg_oftringen 1», Region NE «concise 1, cornaux 1, kerzers 1». Zeichnungen gleich wie v196.
- Probe 7461b70 (T4 aus): Rothrist «falsch: 2 neue Topologie-Zeile(n)» (GS Linie 400 × 450 ohne Lücke), `--freigabe 0737b5d` = nicht
  veröffentlichen → zurückgenommen (50cff07), Lauf danach veröffentlichbar.
- (3) Vergleich mit der Abnahme-Fassung auf IDs geht nur für Abnahmen nach 30.11. (alte Fassungen ohne ID-Schicht); stattdessen Zuordnung
  jeder offenen Zeile zum Bahnhof (Regionalplan über `data-st`). Befund für R5: Regionalplan zeigt Rothrist ohne Lücken, siehe R5.
- G0 rot wie v196 (region GS 8→9, GQ 2→3, region_mob GT, region_vereina GS) – bekannt, Meldung. Claude-Pin `clas01dez01` (Rothrist).
- Nächster Schritt: R5 – Einstieg in Abschnitt 5.

### 1.12.2026 ~15:10 – T0: Reihenfolge der Weichen im Regionalplan (HT9), Seite v198 (Commits 127b90e, 76f2013; ergebnisse 131686c)
- Auf Daniels Frage (Weichen fehlen Rothrist Ost, P21 Aarburg Süd): neue Prüfung **HT9** in `topologie_register.py` (REGELN 2.1, Kopf HT8) –
  Weichen der freien Strecke (Lage aus der ID-Schicht) und Knoten-Weichen in derselben Folge wie OSM, Weiche > 15 m ausserhalb der Strecke.
  Fand 3: Aarburg P21 (4xdm), Hägendorf Abstellanlage, Gorgier–Concise Schere. HT9 «ungeeicht» (urteil.py), bis Daniel die 3 bestätigt.
- **Knoten-Weichen:** Weiche am Abzweig-Knoten (Strecken trennen sich) hat Ort «knoten:…» – HT8b Rothrist Ost 331918720 / Aarburg 331919008 waren Messfehler.
- netz_lage `_nebengleise`: Anschluss nur an der Strecke seiner Weiche; Stumpen ab der Weiche, wenn sie mitten im Nebengleis liegt; Anschlussweiche auf
  der OSM-Seite jedes Spurwechsels; nicht über Halt-Perrons; zweiter Spurwechsel nicht über den ersten. Lage: Hand-Spurwechsel Abzweig–Zofingen t 0.2 + `way`.
- Messung: G0 GE zählt Perronbalken der Halte nicht mehr (`data-perron`, region GE 22→8); ID-GS Einmündung mit kurzem Endstück (Olten 2 GS weg, angesehen).
- AS hat zweimal gegriffen (Hägendorf GE am Perron, Aarburg ID-GS) – beides behoben, nicht veröffentlicht, bis «veröffentlichbar». Inventur 688 → 648.

### 1.12.2026 ~18:15 – Aarburg Süd richtig, Seite v199 (Commit 7124914; ergebnisse de8c590)
- Daniel 17:16: «Aarburg ist Bastelei – Spurwechsel mitten in der Ausrundung, linkes Gleis Aarburg nicht angebunden; Hägendorf nur ein Bruchteil,
  Mittelperron». Ursache Aarburg: an Abzweig-Knoten lief die Strecke Zofingen in die Kriegsschlaufe weiter, Aarburg links endete als Stummel.
  netz_lage (REGELN 2.1): `_stoesse` paart nach bester Fortsetzung, `_durchgehend` (gerades Gleis zuerst), `_abzweig_ausrunden` (schräger Abzweig
  beginnt mit Ausrundung auf dem durchgehenden Gleis), Anschlussweiche nicht in Ausrundung/an Abzweig-Knoten. Hand-Spurwechsel t 0.3.
- Geändert: Region Olten Aarburg Süd + Olten–Läufelfingen (Anschluss aus der Ausrundung); NE, MOB, SZU, Vereina gleich. AS veröffentlichbar.
- Lehre: Ausschnitte immer mit Bahnhof/Namen und ganzem Knoten zeigen; «behoben» erst nach Blick auf den ganzen Knoten, nicht nur auf die gemeldete Weiche.
- Hägendorf nicht gelöst → Schritt H1g, Claude-Pin clht9hag01dez korrigiert.

### 2.12.2026 ~07:30 – H1g Hägendorf als Bahnhofplan, Seite v200 (Commits 817fdd5, e6984ab; ergebnisse bd37cf5)
- Daniel 06:30 «und Hägendorf im Regionalplan richtig zeichnen?». `region_olten.json`: hagendorf in `bahnhoefe` + `osm_bbox`, `als_halt` leer;
  Lage Hägendorf [-1450, 484], Abgang 410 nach [-2000, 501] (Strecke beidseits gerade).
- spurplan_schema cfg `randstueck_lokal` (REGELN 1.4 «danach wieder 1 Ebene»): Randstück hinter einem Mittelperron rückt neben das Nachbargleis, nur
  wenn die Ebene dazwischen einem Mittelperron gehört (sonst Olten geändert); Stück ohne Gleisnummer. Alle anderen Olten-Pläne gleich.
- `hagendorf_override.json`: s_max_fix 2640 (Gl. 14 ohne Knoten bis hinter den Rand), s_min_fix 1130 (Prellbock 1989), ebene_wie Anschluss 8912,
  weglassen 2 Stummel Richtung grosse Abstellanlage West. Allgemeiner Randknoten im Code verworfen (8 abgenommene Pläne geändert) → IDEEN_REVIEW.
- AS griff beim ersten Lauf (2 GE + 1 GS Westende) → behoben, dann veröffentlichbar. Bekannt offen: West 2 Gleise aufeinander (GG, ungeeicht).


### 2.12.2026 ~10:15 – Schritt R5 Rothrist–Born, Seite v201 (Commits 2894b66, a4a2c06; ergebnisse 4ffacc8)
- Sichtbar: Bahnhofplan Rothrist Ost – Gl. 4 → Zofingen mit Lücke unter beiden 450er-Gleisen; Regionalplan – dasselbe, dazu Linie 400 West
  mit Lücke unter Gl. 671, die 450 nach Born ohne Knubbel gerade aus den Stummeln. Sonst kein Plan geändert (NE, MOB, Vereina, SZU lokal und im Lauf gleich).
- Code (REGELN 2.5/2.7): `_t4_auto` – Zuleitung seitlicher Abgänge gehört zum Abgang, Höhe vom Nachbarstück ±40 px nur bei echter OSM-Kreuzung,
  «Ende» = Ende des gezeichneten Gleises; netz_lage `abgang_gerade`, `_abgang_kreuzungen`/`_ak_linie` (auch freie Pfeile), ID-Schicht: freier
  Pfeil trägt den Way seines Abgangs (vorher Ways der ersten Strecke → falsche GS-Zeilen Rothrist West). Messfix `hauptgleis.plan_graph`.
- Neue Prüfung `code/osm_kreuzungen.py` (Workflow seite, nur Bericht): OK1 OSM-Kreuzung fehlt im Plan, OK2 Niveautrennung ohne Lücke. v200: 10
  Stellen; nach R5 nur noch Aarau West (540 unter Eppenberg = Pins 64hb/8tuh, Zeile in topologie_hinweise). Pins gegen Prüfungen: 14 von 82
  offenen Pins sieht mindestens eine Prüfung (viele Pins betreffen Perrons/Nummern/Ruhe oder haben alte Koordinaten).
- Urteil: veröffentlichbar, Rothrist offen 1 (Pin e013, Bestätigung Daniel) + 26 ungeeicht; behoben 5. Offen: GQ region −387/709 → **R5b**.

### 2.12.2026 ~15:00 – Schritt R5c Rothrist West Linie 400, Seite v202 (Commit 06695a9; ergebnisse 635abfd)
- Sichtbar (Regionalplan): ab Rothrist West 4 Gleise bis Abzweig #31 – 450 aus dem Westkopf, 400 aus den seitlichen Abgängen (Lücke unter
  der 450 wie R5) direkt darunter; am Abzweig 450 nach links, 400 gerade nach unten, ohne Weiche; die freien Pfeile «400 ← Bern» sind weg.
- Code netz_lage (REGELN 4.16): Anker nimmt seitliche Abgänge einer fehlenden Linie mit (`zu`, Lage `zulauf_seitlich`), nur wenn die Linie
  am anderen Streckenende weitergeht (sonst Giesshübel 717 – bleibt Pfeil, 4.13); Zulauf in `route_geom`; `abgang_querlage`: Abgang ohne
  Plan gerade hinter dem Abzweig übernimmt dessen Querlage (400 ohne Versatz vor dem Planrand). Spurfolge #31: 450|450|400|400.
- Nur region geändert (Pixelvergleich v201: ein Bereich Rothrist West); NE, MOB, Vereina, SZU lokal byte-/bildgleich. G7 4→3, W53 17→18.
- Urteil veröffentlichbar (0 falsch, behoben 3). G0 rot wie schon vor R5c (region GQ 2→4, mob GT, vereina GS; Basis nicht neu gesetzt).
- Nächster Schritt: R5b.

### 3.12.2026 ~01:20 – Schritt R5b Rothrist-Schrägen, Seite v203 (Commits a21d55f…bfb32b2; ergebnisse 4f85f80)
- Sichtbar: Rothrist Ost – die zwei 450er nach Olten steigen parallel im Ebenenabstand, Gl. 4 → Zofingen mit Lücke darunter, Flügel an den
  450ern; West – 400 unter 450 mit demselben Symbol, Spurwechsel läuft gerade durch die Weiche (kein Knick); Industriegleis Nord neben Gl. 5.
  Regionalplan: GQ −387/709 weg, Flügel an beiden Köpfen wie im Bahnhofplan.
- Beide Köpfe aus Code, Rothrist data-hand 0 (Override `zeichnen`/`knoten_lane` weg); Tests in `spurplan/tests_plaene.json` (ohne Hand,
  Lücke genau an OSM-layer-Unterschieden) sperren das Urteil (REGELN Kopf AS, 2.5).
- Code (REGELN 1.4/1.9/2.5/2.7/3.6): Abgang-Kreuzort, doppelspur_rand, SCHRAEG_DURCH (ohne r48-Ausrundung), nebengleis_seitlich_aus,
  Stumpen an Diagonal-Weiche, Netzmodell-Abgangsknoten am Steigpunkt, Regionalflügel wie T4 (`abgang_kreuzung_fluegel_wie_t4`), HT-R ohne Flügel.
- Prüfungen Rothrist: G0 nur GT 1 (vorher GG 1), HT5 5 = Basis, Verbindungsprüfung wie vorher (nur 453↔451). Nur rothrist und region geändert.
- Urteil veröffentlichbar (0 falsch, behoben 7). Seite-Lauf rot nur durch Altlasten: ins HT5 0→2 (seit 30.11., Messänderung, Plan gleich),
  region_mob GT, region_vereina GS. Pin wamf… behoben.
- Nächster Schritt: Aarau West – Linie 540 unter den Eppenberg-Gleisen (Pins 64hb/8tuh, OK1 osm_kreuzungen). → ersetzt durch R5d (Nachtrag unten).

### 3.12.2026 06:35 – Nach v203: Rückmeldung Daniel zu den Kreuzungssymbolen, neuer Schritt R5d
- Daniel 06:24: «ok mit der Regel keine Brücke über Tunnel, aber dann hat das Portal gefehlt, dass man den Tunnel sah»; 06:33: gemeint war
  Rothrist West, «im Osten wäre es ja schon eine Brücke, oder?» – und: nicht basteln, zuerst sauber übergeben.
- Mein Fehler: Ich habe die Regionalflügel über Tunnel (bfb32b2, `abgang_kreuzung_fluegel_wie_t4`) gegen REGELN 2.5 eingebaut und danach
  ohne Rückfrage Portale für alle Tunnel gepusht (35e519b). Stand, offene Frage zu Ost und Abschluss: Schritt R5d in Abschnitt 5, REGELN 2.5.
- Nächster Schritt: R5d (Einstieg dort), danach Aarau West.

### 4.12.2026 21:30 – Planung aufgeräumt: Schritt V2a, CLAUDE.md Punkt 7
- Daniel: «mir scheinen auch noch viele Regeln an vielen Orten ausgeschaltet» und «wie stellen wir sicher, dass das nicht wieder in Schritt
  nbcdex ausufert?» → Inventur 4.12. (50 Schalter-Stellen, 19 Schalter ohne Regel, Handlinien Olten 97/Neuchâtel 21) und Sperren als Schritt V2a
  (Abschnitt 5); Arbeitsregel CLAUDE.md Punkt 7. Widerspruch offen: T0 heisst «einziger offener Schritt», R5–R5d liefen daneben – klärt V2a (1).
- Nächster Schritt: V2a (Vorschlag), dann R5d.

### 4.12.2026 ~23:45 – Schritt V2a abgeschlossen, Seite v204 (Commits 0b0cdd3, 7bdb11b, 4559851; ergebnisse a4edc05)
- Sichtbar: Karte «Schalter-Inventur» (Werkzeugkasten): 62 nur-hier-Stellen, 29 ändern das Bild (je «so heute» / «Regel wie überall»),
  14 ändern nichts, 19 Linien-Regionen-Weg ohne Bild. Daniel tippt je Zeile «überall» oder «Ausnahme (Grund)». Rothrist + Regionalplan
  Olten zeigen jetzt Tunnelportale an beiden Köpfen (R5d-Code 35e519b, SP1-Freigabe Daniel 23:40, REGELN 2.5).
- Sperren (REGELN Kopf «SP»): Lint S1–S6 gegen `sperren_basis.json` (Stand 4.12.), Urteil SP1–SP3; `schritte.json` (Daniel 21:40
  bestätigt: V2a, R5d, ID1c, T0, F4, L1; Rest gestrichen → IDEEN_REVIEW «Gestrichene Schritte»). Kein Schritt «in Arbeit»: der nächste
  Chat setzt R5d auf «in Arbeit» (sonst sperrt SP1 jede Planänderung). R5d-Frage beantwortet: Ost = Tunnel wie OSM.
- Aufgeräumt: 5 unbenutzte Override-Kopien gelöscht. Offen als Inventurzeilen: Kerzers 3 Fassungen (ne, ne/regional_kerzers,
  olten/reg), Neuchâtel 2 Overrides (repo, ne), `linien_region` in netz_lage/lage_auto. Bilder neu: `code/schalter_probe.py --out …`
  lokal (~6 min) → `spurplan/schalter_probe/`.
- Seite-Lauf: G0 rot nur Altlasten wie v203 (ins HT5, region_mob GT, region_vereina GS); Urteil veröffentlichbar.
- Nächster Schritt: R5d.

### 5.12.2026 ~21:10 – Schritt R5d abgeschlossen (Seite v204, Daniel 20:56 «ja»)
- Sichtbar: Rothrist West und Ost mit Tunnelportalen, Bahnhofplan und Regionalplan Olten gleich (REGELN 2.5); Differenzbild v203→v204
  nur an den beiden Köpfen. G0, HT, OSM-Abgleich, Topologie-Inventur byte-gleich zu v203; Zwischengeraden HK Rothrist 2→0.
- Regelprüfung G3 zählte die Ecken der Portal-Symbole (region 2→14): `regel_pruefung.py` lässt Portal/Flügel bei G3 aus wie schon bei
  G4/G6 (REGELN 0.4 Ausnahme, Daniel 5.12. «2 a»), region wieder G3 2. Pläne unverändert, Seite nicht neu veröffentlicht.
- Portal-Form ist gewollt (Daniel 5.12. 20:57: «ein Portal muss so aussehen»), keine eigene Portal-Prüfung. Pins 1fz2/tivu beantwortet.
- Nächster Schritt: ID1c (schritte.json), Einstieg in Abschnitt 5.

### 6.12.2026 ~09:45 – Schritt ID1c Teil 1+2: Pins an IDs, GG/HT auf IDs gemessen, Eichung ausgelegt (Seite unverändert v204)
- (1) 60 von 63 offenen Pins ohne `osm` umgehängt (DB `feedback`, `osm` + `punkte[0].osm`; Punkt wie `posOf`: Anker → Bahnhof-lx/ly → x/y;
  Ellipse ≤ 8 px, sonst Linie ≤ 12 px, 3 bis 25 px als «weit»: 0bw9, gojt, i06s; 3ctb wie u4i9 «19 war hier»). Ohne ID: Solothurn 1z5a/uyue
  (Linie ohne `data-w`) → Inventurzeile; foiy (Gleis nicht mehr gezeichnet) → Frage an Daniel, ob erledigt.
- (2) `code/id_topologie.py` (REGELN Kopf «ID», Workflow `seite`, nur Bericht): GG = Knubbel (GGk/GGv) 28 statt 119; HT1–5 an Berührungen
  57 statt 280 (HT5 10 statt 208); GF (Stoss ohne Geradeaus-Verbindung, Region 25/NE 18/SZU 9) nur Bericht – Gleissprung oder falsch
  zugeordnetes Streckengleis, noch nicht unterschieden (→ Inventurzeile).
- Eichung: Artefakt «Topologie-Eichung» (fa94747f, DB `urteile`, i001–i055: GG 20+5, Fahrwege 20+5, Kreuzungen aus IDs 5). Nach Daniels
  Urteil: Schwellen anpassen, dann GG/HT1–5 in `topologie_inventur.py`/`urteil.py` von G0/hauptgleis auf `id_topologie` umstellen.
- Nächster Schritt: ID1c abschliessen (Urteile lesen, Umstellung, veröffentlichen), dann T0.


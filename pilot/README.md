# Pilot P0 – SAT-Layout (Branch `pilot-sat`, nie nach main ohne Daniels Entscheid)

> **Status 12.12.2026: zurückgestellt (hold), zurzeit nicht übernommen.** Daniel 12.12. 21:08: «im Moment scheint mir der Code noch nicht
> vielversprechend genug» (Wettingen–Killwangen, Mägenwil, Zwischengeraden Solothurn Gl. 1/2) – Sorge, wieder in ein Labyrinth aus
> Einzelkorrekturen zu geraten. Der Branch bleibt als Referenz; letzter Stand Code `d7ef3f5`, Ergebnisse `ergebnisse-pilot` `e300da0`,
> Artefakt «Pilot SAT-Layout» v14. Bilanz unten («Bilanz P0–P2»); übertragbare Ideen stehen auf main in `spurplan/IDEEN_REVIEW.md`.

Schritt P0 (Daniel 6.12.2026, `spurplan/schritte.json`): Bahnhofpläne aus der Topologie mit einem Löser (CP-SAT, nach
Luteberget & Johansen «Drawing with SAT», 2021) zeichnen und neben dem heutigen Plan mit denselben Prüfungen vergleichen.

- `sat_layout.py` – Daten → Topologie-Graph → Richtung/Reihenfolge → CP-SAT-Layout → SVG mit ID-Schicht (Kopf der Datei erklärt die Stufen)
- `vergleich.py` – misst heutigen Plan und Pilot mit `spurplan/code/grundpruefung.py` und `id_topologie.py` (unverändert)
- `stationen.json` – Eingabe je Bahnhof: OSM-Ways und Knoten des heutigen Plans (bestimmen Umfang und Fenster), kein Override
- Workflow `.github/workflows/pilot.yml` – nur auf diesem Branch, schreibt nach Branch `ergebnisse-pilot`

Lokal: `python3 pilot/sat_layout.py konolfingen --osm schweiz_bahn.json.gz --out /tmp/pilot --zeit 90`

## P0T2 – Region Baden–Limmattal (Daniel 8.12.2026, Umfang bestätigt 9.12.)
- `region_umfang.py` + `regionen/baden_limmattal.json` – Umfang aus OSM: Bahnhöfe nach SBB-Kürzel (atlas ↔ OSM ≤ 150 m), Strecken
  als kürzester Weg auf Streckengleisen, Nebengleise im Bahnhofsbereich, Planränder und RBL-Ausschluss; Karte `_umfang.png`, `_lupen.png`
- `region.py` – Zerlegung in Bahnhofsfenster (Weichen ≤ 500 m längs Gleis oder gleicher nächster SBB-Betriebspunkt), Fenster einzeln mit
  `sat_layout.layout` (bei Unlösbarkeit: Bedingung «Endpunkt auf der Seite» weich, jede Verletzung als Befund), Anordnung der gedrehten
  Fenster (45°-Schritte) und oktilinearer Strecken mit CP-SAT (Reihenfolge nach Geografie hart ab 800 m), ein SVG mit ID-Schicht
- Workflow `pilot` (Push auf pilot-sat): rechnet die Region und misst mit `vergleich.py --region` (grundpruefung, id_topologie)

## P1 – Regeltabelle: wo jede Regel im SAT-Kern sitzt (Daniel 9.12.2026, `schritte.json` P1)
Je Regelzeile aus `spurplan/REGELN.md` (Ebenen 0–5, Stand main b930083): **hart** = Bedingung im Modell (unlösbar → Befund, nie still),
**Kosten** = Gewicht in der Zielfunktion, **Zerlegung** = wie Region und Fenster geschnitten/zusammengesetzt werden, **Zeichnen** = nach
dem Löser beim SVG, **entfällt** = vom Modell schon garantiert oder keine Layout-Regel. Spalte «Pilot» = Stand P0T2 (✓ da, teils, fehlt);
Spalte «P1» = was dieser Schritt tut (Gleise), «später» = Perrons/Nummern/Schilder oder kein Testfall. Die Regel selbst steht nur in REGELN.md.

<!-- REGELTABELLE -->
| Nr | Kurz | SAT | Wie im SAT-Kern | Pilot | P1 |
|---|---|---|---|---|---|
| 0.1 | Topologie stimmt | hart | Graph 1:1 aus OSM (Weiche, DKW, Prellbock, Rand); Kanten überlappen nur ganz über/unter | ✓ | bleibt |
| 0.2 | Reihenfolge wie Karte | hart / Kosten | **hart nur Hauptgleis ↔ Hauptgleis**, Nebengleise schwache Kosten (heute 1000 für alle Paare → Hauptgleise weichen Nebengleisen aus) | teils | ja |
| 0.3 | Jede Weiche ab Hauptgleis sichtbar | hart | jede Weiche ist ein Knoten mit eigener Ast-Kante | ✓ | bleibt |
| 0.4 | Keine 90° | hart + Zeichnen | eine Schräge (dx = dy), Ausrundung beim Zeichnen | ✓ | bleibt |
| 0.5 | Parallel bleibt parallel | hart + Zerlegung | im Fenster Ebenenraster; in der Region Bündel als Einheit im Korridor | teils | ja (Region) |
| 0.6 | Ruhe | Kosten | Ebene 5 | teils | ja |
| 0.7 | Detailgrad | Zerlegung | Schwelle 3.1 | fehlt | später |
| 0.8 | Darstellung | Zeichnen | | teils | später |
| 0.9 | Kartographische Freiheit | Kosten | Spalten statt Meter, Breite/Höhe als Kosten | ✓ | bleibt |
| 0.10 | Hinweise nach Priorität | entfällt | Seite, keine Layout-Regel | – | – |
| 1.1 | Ebenen, eine Schräge | hart | ganzzahlige Spalten/Ebenen, Diagonale dx = dy | ✓ | Region: gleicher Winkel auch in gekippten Fenstern |
| 1.2 | Ausrundung überall | Zeichnen | | ✓ | bleibt |
| 1.3 | Einheitlicher Winkel | hart | eine Schräge je Plan; Region nur leichtes Kippen (≤ 8°) statt 45°-Drehung | teils | ja |
| 1.4 | Doppelspur 1 Ebene, durchgehend | hart (Kosten falls unlösbar) | Paar gleicher Linie 3–6,5 m nebeneinander → benachbarte Ebenen, ausser Mittelperron; gilt über Fenstergrenzen | fehlt | ja |
| 1.5 | Nebengleise enger | Zeichnen | halbe Ebenen für Nebengleis-Paare | fehlt | später |
| 1.6 | Kein Knubbel | Zeichnen | | ✓ | bleibt |
| 1.7 | Kein Gleis deckt ein anderes | hart | Paare überlappender Kanten ganz über/unter | ✓ | bleibt |
| 1.8 | Ebenenwechsel nur an Weiche | entfällt | vom Modell garantiert (Schräge nur an Kantenenden = Knoten) | ✓ | – |
| 1.9 | Zwischengeraden entfallen | Kosten + hart | Kosten höher als ein Knick im Hauptgleis; Schräge Weiche→Weiche in einem Zug (wie DKW-Schere) auch ohne DKW | teils | ja |
| 1.26 | Nebengleise nah am Stamm | Kosten | Abstand Nebengleis-Kette ↔ Stammgleis statt nur Gesamthöhe | teils | ja |
| 1.10 | Abstand am Planrand | hart | Port: gleiche Linie 1 Ebene, verschiedene Linien 2 | fehlt | ja |
| 1.11 | Strecke nach letzter Weiche gerade raus | hart | offenes Ende ohne Schräge | ✓ | bleibt |
| 1.12 | Abgang mit Linie und Ort | Zeichnen | | fehlt | später |
| 1.13 | Pfeil nur ≥ 300 m | Zerlegung | kurzes Ende = Prellbock | teils | bleibt |
| 1.14 | Pfeile nur nach aussen | hart | offenes Ende auf dem Fensterrand | ✓ | bleibt |
| 1.15 | Bündel knickt mit gleichem Querabstand | Zeichnen | Gehrung je Gleis | teils | ja (Region) |
| 1.16 | Weichen ≤ 150 m hinter Abgang als Stummel | Zerlegung | | fehlt | später |
| 1.28 | Nebengleis läuft aus an Verzweigung | Zerlegung | | – | später |
| 1.27 | Bahnhofsachse läuft durch | Zerlegung | Korridor = Achse über die Fenster | fehlt | ja |
| 1.30 | Kein loses Ende | hart | jedes Ende ist Prellbock, Pfeil oder Knoten | ✓ | bleibt |
| 1.17–1.20, 1.29 | Perrons, Nummern | Zeichnen (+ hart: Platz quer) | Perron als Platzhalter-Ebene zwischen zwei Gleisen | fehlt | später |
| 1.21 | Grün aus Fahrwegen | Zeichnen | | teils | später |
| 1.22 | Meterspur braun | Zeichnen | | ✓ | bleibt |
| 1.23 | Disused nicht | Zerlegung | Daten | ✓ | bleibt |
| 1.24 | Hauptgleis aus Funktion | Zerlegung (Daten vor dem Löser) | bestimmt, welche Kanten Strecke sind (heute nur «ohne service») | teils | ja |
| 1.25 | Gleis bleibt Gleis | hart | Mindestspalten waagrecht | ✓ | bleibt |
| 2.1 | Weiche wie real | hart (längs) / Kosten (Seite) | Reihenfolge längs hart; **Seite nur schwache Kosten unter der Ruhe** (Daniel 9.12.: «Weichenseite ist egal, besser es gibt schöne Pläne»; heute 400) | ✓ | ja (Gewicht senken) |
| 2.2 | Spurwechsel eine Diagonale | hart | Kante Weiche–Weiche = eine Schräge; mehrteilige Ways ohne Weiche sind schon eine Kante | ✓ | bleibt |
| 2.3 | Weichenstrasse | hart / Kosten | Schräge läuft durch, nähere Gleise zweigen ab | teils | ja (mit 1.9) |
| 2.4 | DKW / Schere | hart | Kreuzung in der Mitte zweier Schrägen | ✓ | bleibt |
| 2.5 | Kreuzung ohne Verbindung | hart + Zeichnen | Schnitt nur, wo OSM kreuzt (Niveautrennung oder gleiche Ebene), sonst verboten; Lücke/Portal beim Zeichnen | teils | ja (Region GS) |
| 2.6 | Abzweig ausgerundet, geht weg | hart + Zeichnen | Ast-Kante, Abgang am Fensterrand | teils | ja |
| 2.7 | Bündel knickt gemeinsam | Zerlegung + Zeichnen | Bündel als Einheit, Gehrung | teils | ja |
| 2.8 | Gleisdreieck ruhig | Zerlegung + Kosten | zwei Korridore, Schenkel ≤ 90° | teils | ja (Wettingen–Würenlos–Killwangen) |
| 2.9 | Kreuzungsbahnhof X | Zerlegung | zwei Korridore kreuzen im Fenster | fehlt | später |
| 2.10 | Anschlussgleise gedrängt | Kosten | Breite | ✓ | bleibt |
| 2.11 | Kopfgleise | Zerlegung | Prellbock-Knoten | ✓ | bleibt |
| 2.12 | Meterspur neben Normalspur | Zerlegung | | teils | später |
| 2.13 | Schiebebühne | Zeichnen | | fehlt | später |
| 2.14 | Tunnelportal | Zeichnen | | fehlt | später |
| 2.15 | **Strecke ist Fixpunkt**; Linie > 30° = seitlicher Abgang | hart + Zerlegung | durchgehendes Streckengleis behält im Fenster seine Ebene ausser an seinem eigenen Spurwechsel/Abzweig; Linie > 30° von der Achse wird an ihrer Weiche Port zur Seite, nichts dahinter | fehlt (heute Knick-Kosten 30 < Reihenfolge 1000) | **ja** |
| 3.1 | Grosser Knoten nur Hauptgleise | Zerlegung | | fehlt | später |
| 3.2–3.5 | Planfenster, Schnitt an ruhiger Stelle, jeder Betriebspunkt, Kreuzungsgleis | Zerlegung | Fenster aus Weichen ≤ 500 m bzw. gleicher nächster Betriebspunkt | ✓ | bleibt |
| 3.6 | Anschlussanlagen im Bahnhofplan | Zerlegung | | teils | bleibt |
| 4.1 | Verkettung nach Strang | hart | **Gleisfolge am Port vom Nachbarn als feste Vorgabe** | teils (2 Bündel vertauscht) | ja |
| 4.2 | Ein-/Zweispurwechsel | entfällt | Weiche im Graph | ✓ | – |
| 4.3 | Reihenfolge wie Karte (Region) | hart | Paare ab 1,5 km wie REGELN (P0T2: 800 m) | ✓ | ja (1,5 km) |
| 4.4 | Bahnhof nach geradestem Anschluss, leicht kippen | Zerlegung + Kosten | Fenster liegt auf seiner Korridor-Achse, Kippen ≤ 8° | fehlt (45°) | ja |
| 4.5 | Gerade Strecke, kette_paarung | hart + Kosten | Strecke zwischen zwei Fenstern ohne Querversatz; Versatz nur fürs ganze Bündel | teils | ja |
| 4.6 | Bündel zwischen zwei Plänen | Zerlegung | | teils | ja |
| 4.7 | Nebengleise auf freier Strecke bleiben | Zerlegung | Anschlussweiche = kleines Fenster | ✓ | bleibt |
| 4.8 | Wenige Kreuzungen | Kosten (+ hart 2.5) | | teils | ja |
| 4.9 | Streckenlänge gestaucht, gleichmässig | Kosten | Länge je Strecke längs der Korridor-Achse als Variable, Ziel c0 + c1·km^p, Abweichung kostet; Halte gleichmässig verteilt | teils | **ja** (Teil B) |
| 4.10 | Perimeter | Zerlegung | Umfang aus OSM | ✓ | bleibt |
| 4.11 | Ein Bauweg | entfällt | ein Kern für Fenster und Region | ✓ | – |
| 4.12 | Abgangswinkel statt Knick | Zeichnen | Winkel des Abgangs frei 20–75° | fehlt | ja (Korridor-Abgänge) |
| 4.13 | Jede Linie mit Pfeil | hart | offenes Ende = Pfeil | ✓ | bleibt |
| 4.14 | Strecke bis Planrand geradeaus | hart | Teil von 2.15 | teils | ja |
| 4.15 | Achsen-Gerüst | Zerlegung | **Korridore zuerst** (Ketten über die Fenster, Richtung aus Sehne auf 15°), Fenster hängen daran | fehlt | **ja** |
| 4.16 | Abgänge ins Bündel ihrer Strecke | Zerlegung | Bündel laufen über Abzweige weiter | fehlt | ja |
| 5.1 | Keine Treppen | hart + Kosten | Mindestlänge zwischen zwei Schrägen einer Kante | ✓ | bleibt |
| 5.2 | Keine unmotivierten Ecken | Kosten | Knick-Kosten | ✓ | bleibt |
| 5.3 | Weniger S-Kurven | Kosten | neu gezählt: **Ebenenwechsel in Hauptgleisen** | teils | ja |
| 5.4 | Parallele Bündel durch Knicke | Zeichnen | Gehrung | teils | ja (Region) |
| 5.5 | Gleichmässiger Bahnhofsabstand | Kosten | im Korridor: Abstand benachbarter Bahnhöfe ∝ gestauchte Distanz (Abweichung kostet, Daniel 9.12.) | fehlt | **ja** (Teil B) |
| 5.6 | Kurze Bahnhöfe | Kosten | Breite | ✓ | bleibt |
| 5.7 | Wenige Kreuzungen | Kosten | | ✓ | bleibt |
| 5.8 | Lage nahe Karte | Kosten | Richtung je Korridor | ✓ | bleibt |
| 5.9 | Kurze Nebengleise | Kosten | Spalten | ✓ | bleibt |
<!-- /REGELTABELLE -->

**Reihenfolge der Umsetzung in P1** (nach Daniels Okay zur Tabelle): (A) Fenster – Hauptgleis aus Funktion (1.24), Strecke als Fixpunkt hart
(2.15/4.14), Reihenfolge hart nur Hauptgleise (0.2), Zwischengeraden/Weichenstrasse (1.9/2.3), Doppelspur (1.4), Zählung «Ebenenwechsel in
Hauptgleisen» in `vergleich.py`; prüfen am P0-Trio. (B) Region – Korridore zuerst (4.15/1.27), Fenster auf der Achse leicht gekippt (4.4/1.3),
Linie > 30° = seitlicher Abgang (2.15), Gleisfolge vom Nachbarn (4.1/4.5), Bündel über Abzweige (4.16), Kreuzung nur wo OSM kreuzt (2.5), Stauchung und gleichmässiger Bahnhofsabstand längs der Korridore (4.9/5.5, Daniel 9.12.).
Kein Schalter nur für einen Ort, kein Override.

### P1 Teil A – umgesetzt (9.12.2026 abends, Daniels Okay zur Tabelle)
In `sat_layout.py`, für jedes Fenster (Bahnhofplan und Fenster der Region), ohne Ortsschalter:
- **Strecke** (`strecken()`, REGELN 1.24/2.15): Hauptgleis = Kante mit mehr als halber Länge ohne `service`; ein Streckengleis läuft von
  einem offenen Ende (Planrand oder Stummel einer Linie) zum anderen und nimmt an jeder Weiche den geografisch geradesten Ast.
  **Querlinie**: Strecke > 30° zur Achse oder Strecke, die eine andere Strecke an einer Kreuzung/DKW quert (die steilere) – kein Fixpunkt.
- **Fixpunkt hart** (2.15/4.14): an jeder Weiche der Strecke, deren anderer Ast keine Strecke ist, ist der Strecken-Ast gerade; an einer
  Kreuzung/DKW, deren anderes Paar keine Strecke ist, läuft sie waagrecht durch; am offenen Ende waagrecht. Ist ein Fenster so unlösbar,
  rechnet `layout()` es nochmals mit diesen Bedingungen als Kosten (5000) und meldet jede verletzte als Befund (`strecke_verletzt`).
- **Reihenfolge** (0.2): zwei Hauptgleise, deren Querlage über die ganze Überlappung eindeutig ist (> 3 m an 3 Stellen), hart; sonst Kosten
  400 (Hauptgleise), 60 (gemischt), 30 (Nebengleise). **Weichenseite** 400 → 30 (2.1).
- **Leiter/Zwischengeraden** (1.9/2.3): Kante Weiche–Weiche (Ast ↔ Anfang) darf eine einzige Schräge sein, der Weichenanfang darf schräg
  einlaufen, wenn ein Ast die Schräge fortsetzt und der andere waagrecht abzweigt; Zwischengerade im Hauptgleis 150 (> Knick 100).
- **Doppelspur** (1.4): zwei Strecken derselben Linie 3–6,5 m nebeneinander kosten 150 je halbe Ebene über 1 Ebene.
- **Weiche am Fensterrand** (0.1): zwei Gleise im Fenster, ein drittes verlässt es am selben Knoten → Weiche mit offenem Ast (früher still
  zu einer Kante verschmolzen).
- `vergleich.py` zählt **Ebenenwechsel in Hauptgleisen**: ein grünes Gleis wechselt schräg die Ebene und läuft parallel weiter, ohne dass an
  der Ecke ein anderes grünes Gleis geradeaus weiterläuft (Abzweig/Einmündung zweier Hauptgleise zählt nicht); auf der Zeichnung gemessen,
  gleich für heute und Pilot. Workflow `pilot` rechnet das Trio jetzt bei jedem Push.

### P1 Teil B – umgesetzt (10.12.2026 früh)
In `region.py` (Region) und `sat_layout.py`, ohne Ortsschalter, ohne Override:
- **Korridore zuerst** (REGELN 4.15/1.27, `korridore()`): je Linie die Folge der Fenster, geteilt nur an starken Knicken (> 75° oder
  Abweichung > 0,35 der Sehne, Werte aus REGELN 4.15); Rang nach Gleiszahl, dann Länge; jedes Fenster gehört zum ranghöchsten Korridor.
  Baden–Limmattal: 710 Turgi–Baden–Wettingen–Killwangen (−45°), 650 Mägenwil–Mellingen–Langacher (15°), 703 Baden Oberstadt–Würenlos–Otelfingen (−15°).
- **Fenster auf der Achse** (4.4/1.3): Drehung aus dem Korridor (15°-Raster) statt 45°-Schritte; Fenster ohne Achse: eigene Richtung auf 15°.
- **Gerade Strecke auf der Achse** (4.5): zwischen zwei Fenstern derselben Achse läuft das Bündel ohne Knick und ohne Querversatz.
- **Freier Abgangswinkel** (4.12): sonst Port gerade hinaus, Mittelstück in freier Richtung ≤ 75° gegen beide Ports, Port gerade hinein;
  ist die Wende grösser als 75°, gibt es zwei Ecken statt einer.
- **Seitlicher Abgang** (2.15): Linie, die am Port > 30° von der Bahnhofsachse (eigener Geo-Rahmen) weggeht, verlässt ihn schräg zur Geoseite;
  nie zwischen zwei Fenstern derselben Achse.
- **Gleisfolge vom Nachbarn** (4.1/4.5): grosse Fenster zuerst, jedes weitere übernimmt die Folge an den Ports der gelösten Nachbarn hart
  (`G.folge` in `sat_layout.layout`); ein Bündel sind nur nebeneinanderliegende Gleise zum selben Nachbarn (Abzweig dazwischen → getrennt).
- **Seite einer Achse** (0.2/4.3): Fenster neben einer Achse liegt ganz auf seiner Seite – Nachbar nach der Gleisfolge am Port, ausser seine
  Strecke kreuzt die Achse in OSM (dann Geografie); Reihenfolge hart erst ab 1,5 km wie REGELN 4.3 (vorher 800 m).
- **Überlappung**: Fenster getrennt längs einer Achsrichtung (statt umschreibendem Rechteck – 45°-Fenster standen sonst weit auseinander).
- **Stauchung** (4.9/5.5): Länge Port zu Port ≈ 60 + 90 · km^0,75 px, Abweichung kostet (gleiche Formel überall = gleichmässig); Halt ohne Weiche 120 px.
- **Pfeil am Planrand** (1.11, `sat_layout`): mindestens 4 Spalten gerade vor einem Pfeil – sonst sass die letzte Weiche auf der Spitze (HT1 Killwangen Ost).
- `vergleich.py`: Zwischengerade zählt erst ab 3 px (Stücke der Ausrundung in gedrehten Fenstern wurden als «waagrecht» gezählt); alte Stände unverändert.

Offen nach Teil B: 4 der 5 GS sind echte OSM-Kreuzungen (Nationalbahn unter der 710 bei Baden Oberstadt, 698 über die 710 bei Killwangen),
aber auf der Strecke statt an der Brücke gezeichnet; 1 GS am Port Killwangen (698 über ein Fenstergleis). Lange Strecke Langacher–Mellingen
(Achse 650 bei 15° gegen Achse 710 bei −45°, Geografie ab 1,5 km hart). 4.16 (Bündel über Abzweige) nur teils: getrennte Läufe statt Spreizung.
Killwangen bleibt nur mit 1 weicher Bedingung lösbar (Löserzeit-abhängig).

## P2 Teil A – Perrons und Gleisnummern (10.12.2026 abends, `schritte.json` P2)
`perrons.py`, aufgerufen aus `sat_layout.richtung` (finden), `layout` (Bedingungen) und `zeichnen` – gleich für Bahnhofplan und Regionsfenster:
- **Finden** (REGELN 1.17): OSM `railway=platform` (ohne disused) im Fenster; ein Gleis wird bedient, wenn es ≥ 15 m höchstens 3,5 m neben dem
  Perronrand läuft (wie `perron_inventar.py`), mit Seite (oben/unten nach Kantenrichtung). Nur Hauptgleise oder Gleise mit SBB-Eintrag
  (`gleisnummern.json`) sind Perrongleise. Gleis mit SBB-Perronkante (gleiche Nummer) ohne OSM-Fläche → Seitenperron auf der Seite der Kante.
  Unten + oben bedient → Mittelperron (ein Balken), sonst Seitenperron je Gleisseite.
- **Bedingungen**: Balken [lo, hi] ≥ 12 Spalten (84 px, 1.18) auf dem waagrechten Stück; Perronseite hart frei (1.7): jede andere Kante ganz
  links/rechts oder ganz jenseits (Seitenperron ≥ 3 halbe Ebenen, Mittelperron Gleise ≥ 4 halbe Ebenen auseinander, mehr kostet 60 je halbe Ebene).
- **Nummern** (1.20): SBB (`gleisnummern.json`, Release vorbereitung) > OSM `railway:track_ref` in Gleisnummernform; nur Perrongleise; Fenster
  mit einem Perrongleis ohne Nummer; sonst «?». **Zeichnen**: Balken 8 px (`data-perron`), Nummer auf weissem Schild in der Perronmitte.
- `vergleich.py`: Perrons, Perron auf Gleis, Gleisnummern. Ergebnis P1 → P2: Perron auf Gleis überall 0; Trio Topologie gleich; Konolfingen
  Ebenenwechsel 4 → 6, Zwischengeraden 2 → 3; Solothurn Zwischengeraden 3 → 4; Region Ebenenwechsel 19 → 25, GS 5 → 6, GT 1 → 3 (Killwangen).
  Wartet auf Daniels Entscheid (Artefakt v11 «Deine Frage vor Teil B»). Offen: Halte auf der Strecke ohne Perron; Mellingen/Baden Oberstadt
  nur SBB Hilfs-/Dienstkante.

## P2 Teil B – Bahnhöfe stauchen (11.12.2026 nachts, `schritte.json` P2)
Ziel (Daniel 10.12. 22:12, REGELN 5.10): Zwischengeraden ≤ P1 und kürzere Bahnhöfe. In `sat_layout._layout`, gleich für Bahnhofplan und Regionsfenster:
- **Schrägen übereinander** (5.6): zwei Schrägen dürfen über denselben Spalten liegen, wenn ihre Höhenbereiche ≥ `STAPEL` = 2 halbe Ebenen
  getrennt sind; die Schräge am Ende eines Gleises darf über einem anderen Gleis liegen, wenn sie ganz über/unter ihm bleibt (vorher «aussen» hart).
- **Schräge durch zwei Kreuzungen** (1.9): Gleis zwischen zwei Kreuzungen darf eine reine Schräge sein; die Kreuzung sieht dann das andere Ende
  (`Vk`) statt einer Ebene – Spurwechsel über mehrere Gleise ohne Treppe (Wettingen Gl. 5 → 1).
- **Zwischengerade** (1.9): waagrechtes Stück < `ZW_MIN` = 6 Spalten mit einer Schräge an beiden Enden (eigene oder eines Weichenasts) kostet 100;
  **Breite** 25 statt 8 je Spalte (5.6).
- **Zwei Durchgänge**: (1) Modell wie Teil A, (2) neues Modell mit (1) als Startwert (`AddHint`) – (2) nie schlechter als (1) im Mass von (2).
- Perron: Stummel-Pfeil 2 Spalten Luft zum Balken (Solothurn). `vergleich.planlaengen`: Planlänge je Bahnhof der Region (Weichen/Prellböcke längs Achse).

Ergebnis (Lauf 6a24fb5; P1 → Teil A → Teil B): Region Planlänge Summe 5714 → 5965 → 5615 px, Wettingen 1078 → 1162 → 895, Mellingen 434 → 393,
Mägenwil 742 → 708; länger als P1: Baden 721 → 769, Turgi 911 → 987, Würenlos 343 → 399 (Perrons). Region GS 5 → 6 → 5, HT1 1 → 1 → 0, GT 1 → 3 → 0,
GW 1 → 1 → 0, GQ 0 → 0 → 1, Ebenenwechsel 19 → 25 → 22. Trio: Konolfingen Zwischengeraden 2 → 3 → 1, Länge 918 → 1058 → 981; Solothurn
Zwischengeraden 3 → 4 → **4** (offen), Länge 1828 → 1912 → 1772; Champ-du-Moulin unverändert. Mit Zwischengerade 200 (Lauf be71ef7,
`ergebnisse-pilot/versuch_zw200`): Solothurn 3, aber Region GS 6, HT1 2, alle Bahnhöfe länger – verworfen.

### Nachtrag 11.12. 15:09 – Treppen aus Spurwechseln (Daniel: «Solche Zwischengeraden lassen mich noch zögern», Wettingen)
- Ursache: Eine reine Schräge durch eine Kreuzung musste genau ein Gleis weit gehen, und eine Weichenverbindung zwischen zwei Weichenästen
  hatte immer an beiden Enden eine Schräge, mit ≥ `MIN_TREPPE` Spalten waagrecht dazwischen. Lagen die Gleise wegen der Perrons weiter
  auseinander, entstand eine Treppe mit langer Zwischengerade.
- Neu (REGELN 1.9): Die Kreuzung verlangt von einer reinen Schräge nur noch die Richtung (`Vk`). Eine Weichenverbindung Ast–Ast darf eine
  reine Schräge sein (`verb_rein`), und jede Weiche ordnet ihre Äste nach der Höhe des anderen Endes (`Ew`).
- Ergebnis (Lauf d7ef3f5; P1 → jetzt): Region Planlänge 5714 → 3200 px (Wettingen 1078 → 532), Plan 4439×4488 → 3389×3360 px,
  Ebenenwechsel 19 → 18. Konolfingen 918 → 883 px, Zwischengeraden 2 → 2; Solothurn 1828 → 1401 px, Zwischengeraden 3 → 2.
  **Offen**: Killwangen GS 6 statt 5, GT 2 (P1 1); Fenster FEASIBLE nach 180 s, 2 Paarbedingungen weich. Zwischenlauf f455d60 (nur Kreuzung) gleich.

## Bilanz P0–P2 (12.12.2026, Pilot zurückgestellt)

### Was funktioniert hat
- **Topologie aus harten Bedingungen**: Weichenäste, Kreuzungen (Schere/durch) und Reihenfolge sind Bedingungen des Lösers, nicht
  Nachbearbeitung. Im Trio (Konolfingen, Solothurn, Champ-du-Moulin) ab P1 durchgehend 0 Kreuzungen/Gleissprünge/fehlende Weichen;
  Region besser als der alte Kern bei fehlenden Weichen (HT1) und Treppen, sobald der Löser optimal wird.
- **Ohne Override und ohne Ortsschalter**: jedes Fenster (Bahnhofplan und Region) mit demselben Modell; keine Handlinie.
- **Perrons als harte Bedingung** (P2 Teil A): alle Perrons aus OSM/SBB gezeichnet, Perronseite frei, nie ein Perron auf einem Gleis;
  Gleisnummern SBB vor OSM, nur Perrongleise. Übertragbar.
- **Region aus Korridoren** (P1 Teil B): Achsen je Linie, Fenster auf der Achse gedreht, gerade Strecken zwischen Fenstern derselben Achse,
  Gleisfolge vom Nachbarn, Stauchung der Strecken nach einer Formel (60 + 90 · km^0,75 px) – gleichmässige Abstände ohne Einzelwerte.
- **Gestapelte Schrägen** (P2 Teil B): Schrägen dürfen übereinander statt nur hintereinander liegen – Bahnhöfe deutlich kürzer.
- **Spurwechsel als eine Schräge** (Nachtrag 11.12.): durch Kreuzungen und als Weichenverbindung Ast–Ast; Treppe in Wettingen weg,
  Region Planlänge 5714 → 3200 px, Solothurn 1828 → 1401 px.
- **Zwei Durchgänge mit Startwert**: neues Modell startet von der Lösung des alten und wird nie schlechter – gutes Muster, um Modelle
  schrittweise zu ändern.
- **Messung Planlänge je Bahnhof** (`vergleich.planlaengen`) und Vorher/Nachher-Seite mit drei Ständen (P1, Teil A, Teil B).

### Was nicht funktioniert hat
- **Zwischengeraden sind im Modell angelegt**: nur waagrechte Ebenen, Schrägen in festem Winkel, Mindestgerade zwischen zwei Schrägen.
  Drücken Perrons die Gleise auseinander, wird jeder Ebenenwechsel «Schräge – Gerade – Schräge» (Solothurn Gl. 1/2, Mägenwil). Jede
  Korrektur war eine neue Sonderform im Modell – genau das Muster «Einzelkorrekturen», das Daniel vermeiden will.
- **Grosse Fenster sind löserabhängig**: Killwangen (55 Knoten) wird in 3 min nicht optimal, 2 Bedingungen nur als Kosten; jede neue
  Freiheit im Modell machte es schwerer (GS 5 → 6, GT 1 → 2).
- **Messung blind in gedrehten Plänen**: `vergleich.ruhe` zählt Zwischengeraden nur waagrecht – in den schrägen Regionsfenstern immer 0.
  Berichte sahen darum besser aus als der Plan.
- **Strecke und Bahnhof im selben Modell**: eine Bahnhofsfrage verbiegt die Strecke und umgekehrt (Wettingen–Killwangen).

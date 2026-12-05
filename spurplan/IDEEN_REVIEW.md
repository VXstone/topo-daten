# Ideen aus den Reviews (5.11.2026) – Arbeitsliste, noch nicht umgesetzt

Eigene Datei, damit sie nicht mit Übergaben anderer Chats kollidiert. Nach Umsetzung in REGELN.md überführen.

## Regel D. Eckenstein: Geografie ist leitgebend für die Reihenfolge, nicht für die Lage (5.11. 21:20)
- Was auf der Karte klar nördlich (östlich) liegt, darf im Plan nicht südlich (westlich) liegen (Tecknau nicht unterhalb Dulliken).
- Kein Vertauschen, nur weil am Nachbarknoten ein Abgang zu beiden Orten führt.
- Gleiche Höhe ist erlaubt, wenn nötig (Ins auf Höhe Lyss).
- Abstand und Winkel sind frei.
- Umsetzung: L2 mit Toleranz (gleiche Höhe kein Fehler; nur Paare mit deutlichem Kartenabstand, Grössenordnung km). L3 (Planachse > 60° neben Karte) nicht mehr als Strafe – gedrehte Achse ist ok, solange L2 nichts meldet. Danach MOB/Vereina neu messen (MOB-Frage Montbovon/Rochers de Naye/Chamby erledigt sich damit grösstenteils).

## Zeichenlogik (Review Gestaltung)
1. **Bahnhofsausfahrt als Ganzes:** gleichmässig auffächern, Gleisreihenfolge bleibt. Erste Testfälle: Selfranga (Versatz zu Selfranga Süd), Sagliains (Abgang Scuol, V an den Ladegleisen), Chamby (Knick 114). Bevorzugter nächster Schritt.
2. **Bündel als Einheit zeichnen:** parallele Gleise knicken gemeinsam (Treppen verhindern statt zählen).
3. **Kreuzung ohne Verbindung sichtbar:** kleine Unterbrechung im untergeordneten Gleis.
4. **Visuelle Hierarchie:** Nebengleise etwas dünner – Entscheid D. Eckenstein offen.
- Nicht übernommen: fester Winkelsatz 30/45/60° (widerspricht «Kippen ≤ 8° statt Versatz», Château-d'Oex).
- Schon vorhanden: Topologie vor Geometrie (T1–T6), Ruhe (T7), Bewertungsfunktion (Unruhe + lage_suche), Regression (Basis + Differenzbild), Pfeilverkettung (V/S).

## Standards / Blaupausen-Prüfstand (D. Eckenstein 6.11.2026) – Plan, Reihenfolge entschieden
- **Grundsatz:** parallel bleibt parallel im gleichen Abstand – gemessen quer zum Gleis, nicht senkrecht im Plan –, egal wie der Plan gedreht ist und unter welchem Winkel ein Gleis ihn verlässt. Standardisiert wird der Abstand, nicht der Winkel (kein fester Winkelsatz; Kippen ≤ 8° wie Château-d'Oex bleibt erlaubt).
- **Anlass:** h9o9 Sagliains. Im Plan Sagliains · Autoverlad verlassen zwei Nebengleise den Plan unter 60°, die Pfeile stehen senkrecht übereinander (13,2 px) → quer zur Schräge nur 6,6 px, im Regionalplan (Drehung −60°, Massstab 0,42) 2,7 px statt 10 px. Der connector gleicht die ~7 px je Gleis einzeln aus (T7 «leicht schräge Gerade») → ein Gleis läuft schräg.
- **Prüfstand:** jede Reinform/jeden Zusatz aus vorlage.py (Blaupause 2) in Drehungen 0, ±30, ±60, 90° und mit Abgängen gerade/30°/60° erzeugen; automatisch prüfen: Querabstand gleich, parallel bleibt parallel, Pfeile eines Bündels im Gleisabstand, Weichen gerundet, nichts unter 90°; zwei Blaupausen-Bahnhöfe gedreht nebeneinander verbinden → Verbindung gerade. Die Blaupause erzeugt nur die einfachen Bahnhöfe (Neuchâtel); geprüft werden die gemeinsamen Bausteine (Stummel, Pfeile, Ports, Rundungen, connector), die auch die OSM-Pläne (Vereina, MOB) benutzen.
- **Reihenfolge:** nur noch in `UEBERGABE.md` Abschnitt 6 «Fahrplan» (Schritte A, 0, 1–5).
- Perron-Standardlänge 80 px gehört als Standard in die Blaupause (Begutachtung Daniel).
- Entschieden 6.11. abends (REGELN.md «Antworten D. Eckenstein 6.11.2026»): Caux stimmt, Stumpen Gl. 2 dünn; Montreux Gl. 4 rein, Perrons beidseitig; 80 px ok; Nebengleise bleiben, Meterspur-Pfeile braun; Kreuzung: Lücke nur bei Niveautrennung, Gleisdurchschneidung durchgezogen (Details folgen). Zeichenlogik 4 (Hierarchie) damit erledigt.

## Datenaufbereitung (Review topo-daten) – siehe UEBERGABE 5.11. spät
- R1 Release-Gate in vorbereitung.yml, R2 Geometrie in der Änderungssignatur (aenderungen.py). **Umgesetzt 5.11.2026:** betriebspunkte, gleisnummern, ausschnitte und release ohne continue-on-error (Fehler → kein Release, Vormonatsdatei bleibt, stand.json hält Teilfehler fest); sbb, perronkanten, aenderungen bleiben optional. Way-Signatur mit Geometrie auf 1e-5° gerundet. Wirkt ab dem nächsten Vorbereitungslauf.

## Backlog: Topologie in zwei Durchgängen (Idee D. Eckenstein 7.11.2026 22:48)
- Anlass: Montreux Westende (Schere mit Mittelstück, 3 DKW, 2 Durchschneidungen auf ~200 m) – die einfache Erkennung
  (Weiche/Kreuzung je Knoten, feste Suchradien) verfehlt verschachtelte Anlagen.
- Idee: erster Lauf mit der einfachen Lösung; eine Plausibilitätsprüfung merkt «ach nee» (z. B. Hilfsebenen, Knubbel,
  Kreuzung ohne erkannte Struktur, Fahrweg springt die Ebene, Gleisbündel mit vielen kurzen Ways < 20 m) und rechnet nur
  diesen Bereich nochmals mit feinerem Suchradius / feinerer Mustererkennung (Schere, DKW, EKW, Durchschneidung,
  Weichenstrasse) – lokal, nicht den ganzen Plan.
- Voraussetzung: Schritt E (DKW-Automatik) als erstes Muster; Prüfstand (Schritt 1) für die Bausteine.

## Reserve: erst umsetzen, wenn nochmals Stolperer kommen (D. Eckenstein 24.11.2026)
Ideen, die heute je mit einer Ausnahme gelöst sind. Erst angehen, wenn derselbe Fehler an einem weiteren Ort auftaucht – dann hier streichen,
als Schritt in die UEBERGABE und entschieden nach REGELN.md.
- **Falsch getaggte Nebengleise erkennen** (Anlass V4g, Olten Hammer – Bornlinie, Hinweis lld9): ein OSM-Weg mit `service=siding/yard`, der
  Personenverkehr führt (`passenger_lines`), die Liniennummer eines Hauptgleises trägt und ihm entlang läuft, oder fast deckungsgleich (≤ ~5 m) neben
  einem Hauptgleis liegt, ist ein Stück Haupt-/Verbindungsgleis und kein Nebengleis → auf freier Strecke nicht als Stumpen zeichnen, als OSM-Verdacht
  melden. Heute: Ausnahme südlich Olten (REGELN 4.7, `nebengleis_hand`). Wirkt auf alle Regionen → eigener Schritt mit Regression.

## T0 (29.11.2026): Weiche in zwei Bahnhofplänen – Fenster des Nicht-Besitzers kürzen
- Versuch 29.11.: Besitzer = Plan mit näherem Bahnhof (REGELN 3.6), der andere wird mit `SPUR_FREMDE_WEICHEN` neu gebaut
  (Fenster endet vor der Weiche). Colombier/Boudry: Spurwechsel weg, aber die Hand-Linien von Colombier (`zeichnen`, x in px)
  passen nach dem kürzeren Fenster nicht mehr (Gl. 1 Seite Neuchâtel mit Haken) – zurückgenommen. Erst mit Hand-Linien in
  Metern statt Pixeln oder mit Colombier aus dem Code; bis dahin Zeile HT8a in der Inventur.

## Ideen D. Eckenstein 25.11.2026 (Backlog)
- **SVG-Export Regionalplan:** je Regionalplan auf der Feedback-Seite ein Knopf «SVG herunterladen» (Plan zum Weiterbearbeiten/Plotten).
  → eingeplant als Schritt D1 (UEBERGABE Fahrplan), Seitenfunktion, ändert keine Pläne.
- **Handgezeichnete Ausnahme-Knoten (z. B. Zürich HB):** sehr grosse Knoten nicht aus dem Code, sondern als von Hand gezeichneter Plan,
  den der Regionalplan wie einen Bahnhofplan einbindet (Abgänge/Ports wie aus dem Code, damit Verkettung und HT weiter greifen).
  Offen: Format der Handzeichnung, Prüfung gegen OSM (HT) auch für Handpläne. Erst nach F0–F4 (UEBERGABE Abschnitt 0a).

- **Randknoten am Planfenster (2.12.2026, H1g Hägendorf)** – erst umsetzen, wenn nochmals Stolperer kommen: ein Streckengleis-Way ohne
  OSM-Knoten bis hinter den Planrand fällt im Plan weg, das Gleis davor endet an der Weiche als Abgang (Hägendorf Gl. 4 → 14, Way 1316475013).
  Heute je Bahnhof über das Fenster gelöst (`hagendorf_override.json` cfg `s_max_fix`). Ein allgemeiner Randknoten im Code
  (Knoten am Fensterrand einfügen) änderte 8 abgenommene Pläne der Region Olten (Aarburg-Oftringen ganz) – nicht umgesetzt.


- **Strecken-IDs im Regionalplan (2.12.2026, aus R5b):** Die ID-Schicht der Strecken (netz_lage `_GLW`) gruppiert alle
  OSM-Hauptgleise nahe der Strecke quer – Rothrist–Olten trägt so auch 453-Ways (45838717 …), das Gleis Rothrist–Abzweig #31
  der 400 trägt 450-Ways. Dadurch kann der Test «Lücke wie OSM-Ebene» im Regionalplan nicht laufen (nur im Bahnhofplan
  verankert). Idee: Gleise einer Strecke nach Linie (ref der Abgänge an beiden Enden) filtern. Gehört zu ID1c.

- **Eigene Prüfung für Portale (Daniel 5.12.2026, aus R5d):** Die Regelprüfung lässt Portal- und Brückenflügel-Symbole bei G3/G4/G6–G8
  aus (REGELN 0.4 Ausnahme). Idee: die Symbole selbst prüfen – je Tunnel (OSM `tunnel=yes`/layer < 0 an einer Kreuzung) an beiden
  Seiten des übergeordneten Gleises ein Portal, je Brücke Flügel, keine Flügel über einem Tunnel (REGELN 2.5), Portal quer zum
  durchlaufenden Gleis, Bahnhofplan und Regionalplan gleich. Fälle: Rothrist West/Ost, Aarau Eppenberg (Pins 64hb/8tuh «zu viele Portale»).

## Gestrichene Schritte (Daniel 4.12.2026, Schritt V2a, schritte.json) – Backlog, erst wieder als neuer Schritt von Daniel
- **V4d** NE ruhig + Nebengleise kürzen (Teile 1–4 erledigt v173–v176; Rest: weitere lange Bahnhöfe kürzen, REGELN 4.5/5.9)
- **V5/V6** ein Lauf für alle Regionen / Netz West Neuchâtel–Biel–Solothurn–Olten (Zweisimmen dünn→dick, Solothurn Weiche am Knick)
- **S2b** Konolfingen Gleisfeld West (Zielbild 18.11.), **R4** Rothrist im Regionalplan (durch E1 weitgehend erledigt), **S3** Aarau Zwischengeraden mit Weiche
- **V2** Ein Regelwerk für alle – Rest geht in die Schalter-Inventur V2a (Karte «Schalter-Inventur», REGELN Kopf «SP»)
- **R3a/R3b** Ausfahrt als Ganzes, Weichenwinkel mitdrehen + Reparaturpass
- **P2a/P2b** Perron-Modell im Code, Bern und Basel aus dem Code
- **H1/H2** Hinweisrunden Solothurn, Konolfingen (Topologie-Pins dort sind Zeilen der T0-Inventur)
- **N1/N2** Fenster/Abgänge automatisch (Aarau), NE-Bahnhöfe wieder aus dem Code (Typvorlagen weg)
- **5** Montbovon und Prüflauf SBB-Bahnhöfe
- In T0 aufgegangen (keine eigenen Schritte mehr; L1b ist Teil von L1): F0–F3, M1, K, A2, R2, T-SZU2 (Teile 3/3c), Aarau West Linie 540 (Pins 64hb/8tuh)

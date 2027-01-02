# Ideen und gestrichene Schritte – Backlog, nicht entschieden

Nur Backlog (CLAUDE.md Punkt 2). Was Daniel entscheidet, wandert nach `REGELN.md`; ein Schritt daraus entsteht nur, wenn Daniel ihn in
`schritte.json` anlegt (CLAUDE.md Punkt 7). Erledigtes wird hier gelöscht, nicht abgehakt. Ältere Fassung: `git show 3531393:spurplan/IDEEN_REVIEW.md`.

## Lagesuche Region MOB kippt bei kleinen Planänderungen (T0 Chat 6, 19.12.2026) – Befund, Entscheid Daniel
Mit «Pfeil → Stumpen über den ganzen Strahl» (REGELN 1.14, Prüfung GP) **und** «ein Stumpen je Ort» zusammen wählte die Lagesuche
eine ganz andere Region MOB (Drehung Montreux 105°, Montbovon 60° statt Zweisimmen −45°, Chamby −60°, Montbovon 30°; Ergebnis 129 statt 103,
7 neue Befunde GE/GS/HT7 bei Les Avants, Montbovon, Linie 120). Jede der beiden Änderungen allein: Lage wie v214 (lokal nachgerechnet:
`region_lauf.py mob --nur-lage --suche`, nur Montreux neu). Strahl-Prüfung darum zurückgenommen (main 20bb4f1); Montreux behält dadurch
GP +1 (Ostpfeil der Abstellgleise zielt auf Gl. 5). Idee: Lagesuche gegen kleine Planänderungen stabil machen (z. B. von der
veröffentlichten Lage aus starten), dann die Strahl-Prüfung wieder einführen.
**Umgesetzt 22.12.2026 (REGELN 4.15, Daniel «ja umstellen»):** die Suche startet von der veröffentlichten Lage (`veroeffentlicht.json` «lage»). Anlass: «Abgang ohne
Stummel» (5tzi, REGELN 4.12) kippte MOB erneut. Offen: die Strahl-Prüfung (REGELN 1.14) könnte jetzt wieder eingeführt werden.

## Einmündung «Schräge läuft über den Knoten aufs nächste Gleis aus» (GGk Aarau 878/307, Region Aarau 2631.9, Solothurn 863/270) – Befund
Gleiches Muster an allen drei Stellen: ein Ebenenwechsel ohne gezeichnete Weiche (Aarau 302923818 → 313264481, Solothurn 421 an der
Weiche zum stillgelegten 155781194), die Schräge braucht mehr Platz als bis zum Knoten und läuft bis zum Tangentenpunkt T aus; das
anschliessende flache Gleis beginnt aber am Knoten P (vor T) mit runder Kappe → Knubbel. In Aarau ist die Schräge ein seitlicher
Abgang (nicht die Weichenstrassen-Figur). Vorschlag: das flache Gleis beginnt an T, wenn am Knoten sonst nichts gezeichnet ist (Grad 2),
Netzmodell-Knoten auf T (wie `netz_abzweig_gezeichnet`). Solothurn zusätzlich: Brückenstück 25115958 doppelt (Stummel 827–841 = GE/Stoss 840.7).

## Perronlage aus ref und örtlich statt Schwerpunkt quer zur Bahnhofachse (T0 Chat 5, 18.12.2026) – Entscheid Daniel
Befund (kein Override an diesen Orten, alles Code): `spurplan_schema` setzt einen Perron zwischen das nächste Gleis oben/unten seines
Schwerpunkts quer zur Bahnhofachse. In Bögen und bei Sonderperrons stimmt das nicht: Klosters Platz «2;3» landet unter Gl. 3 (f7fo, qotw),
Montreux Normalspur «1» und «3;4;5» landen beide zwischen 214 und 3 (6rwy, dax4, zep8). Uetliberg: OSM hat Perronfläche + Kanten «1»/«2»,
der Code zeichnet alle drei (e92h). Halte im Regionalplan (`netz_lage.py`, k == 1): Seite nach Beschriftungsplatz, nicht nach OSM –
Uitikon Waldegg (txe3); diese Regel stand bisher nicht in REGELN.md. Vorschlag: (1) ref zuerst (Perron zwischen bzw. an den genannten
Gleisen, Seite zum anderen genannten Gleis), (2) sonst Seite örtlich am nächsten Gleis messen, (3) Perronkanten am Rand einer Perronfläche
nicht einzeln, (4) Halt: Seite aus OSM, Beschriftung weicht aus. **Daniel 18.12. 21:34: in T0 aufgenommen (Fehlerart «Perrons», REGELN 1.17).** 19.12.: (1)–(4) umgesetzt → REGELN 1.17.

## Fenster aus Topologie + Gleisende-Typ aus dem Graph (TG1 Teil 2, 15./16.12.2026) – zurückgestellt
Branch `tg1-teil2` (e06c7bf, auf main a7f0d4e gehoben). Geschlossene Nebengleis-Anlagen ganz im Plan (REGELN 3.2) und offenes Ende → Abgang,
wenn das Gleis in OSM weiterläuft. Lokal 286 → 296 (15./16.12.). Eine Runde Ursache (Chat 5, REGELN Ebene 5 «Vergleich»): Anlage nur an
einer Weiche und ≤ 30° zur Achse (Rothrist Nord, Giesshübel-Depot liefen 35–88° weg und schrumpften zu Stummeln), vom Code selbst
weggelassene Gleise (Regel 23, beidseitig abgeschnitten) sind kein Abgang → 288; Rothrist GE, Region Olten HT2/HT7/GGk, Region SZU GGk,
Giesshübel GE/GGk/HT2 weg. Bleiben neu: Montreux Ost + Region MOB GS (Anlage an einer Weiche quert Gleis, OSM-Verbindung an Knoten
1126122358), Region NE GE 3→5 (Onnens-Bonvillars Stücke lösen sich), Giesshübel GS 3→4 (zwei Pfeile mitten im Depot zeigen aufeinander),
Solothurn GGk 1→2. Gewinn: Solothurn GE 11→9, GS 10→9, Montbovon GE 1→0, Region MOB GE 4→3. Wieder aufnehmen erst mit einer Lage für
Anlagen in der Gleisfolge (kein Kreuzen) und einem Abgang-Test «Pfeil zeigt nach aussen».

## ID-Schicht an Weichen nach OSM-Durchgang (TG1 Teil 3, 16.12.2026) – zurückgestellt
Bahnhofpläne: die ersten 2–5 px einer Ausrundung tragen die ID des Streckengleises (Zuordnung ≤ 7 px nach Nähe), darum meldet HT5
«Fahrweg falsch» an Stellen, die richtig gezeichnet sind (Zofingen 2055879903, Neuchâtel 631669669 mit 7-m-Way 1222936424, Tecknau
12328327452, Bevaix 434342847). Versuch: kurze Abschnitte an einem in OSM unmöglichen Übergang (Ast → Ast, kein gemeinsamer Knoten) bekommen
den Way des Nachbarn bzw. den verbindenden Way. Ergebnis lokal: Zeichnung gleich, aber Inventur +7/−1 (Zweisimmen/Solothurn GS: die
richtig beschrifteten Ausrundungen kreuzen sich jetzt «nicht am Linienende»), Zofingen bleibt (60-m-Way auf 9 px gestaucht, Ausrundung
3 px neben Gl. 2). Erst wieder aufnehmen zusammen mit der Prüfung an Weichen (4–18 px Lesefenster) – beides muss gleichzeitig wechseln.
24.12.: die genannten Falschmeldungen sind über die Prüfung gelöst (REGELN Kopf «ID», Seit 24.12.), die Schicht blieb, wie sie ist.

## Umbau des Kerns (Review 6.12.2026, Hebel 2–4) – Entscheid Daniel nach Pilot P0
Befund 6.12.: die Overrides sind zu drei Vierteln Layout (`overrides_liste.py`: Geometrie 177, Schalter 325, Typvorlage 125 – nur
Ortswissen 230 soll bleiben), dazu 69 Achsen- und 77 Warp-Dateien. Ursache: Erzeugung mit Wenn-dann-Regeln, Geometrie entscheidet mit,
was verbunden ist; darum wirkt eine Regel je Bahnhof anders und braucht Schalter.
- **Topologie und Geometrie trennen** (grösster Hebel): Stufen Daten (+ Datenfixes) → reiner Topologie-Graph (Knoten, Kanten,
  Weichenrichtung, Gleisnummer; keine Meter/Pixel) → abstraktes Spurlayout (Gleisreihen, X-Ränge) → Geometrie/SVG. Gleiche Weichenfolge
  = gleiches Bild, egal ob der Bahnhof in einer Kurve liegt. Das Topologie-Register (T0 Teil 1) und die ID-Schicht sind die Vorstufe
  auf der Prüfseite; in `spurplan_schema.py` ist es noch vermischt.
- **Kandidaten + Bewertung statt Schalter:** harte Invarianten (Topologie, keine unerlaubte Kreuzung) und eine Kostenfunktion (gerade
  Hauptgleise, wenige Knicke, gleiche Abstände, kompakt). Statt Bahnhof-Schalter fragen: welche Metrik bewertet das hässliche Ergebnis
  besser als das gewünschte? Hart/weich gibt es schon (REGELN Kopf, 13.11.), das Erzeugen ist noch imperativ.
- **Konkreter Kandidat (Review 2, 6.12.): Layout mit SAT/CP-SAT nach Luteberget & Johansen** («Drawing with SAT», Formal Aspects of
  Computing 33, 2021; Werkzeug railplot): Knoten auf eine Achse (Kilometrierung) projizieren → Reihenfolge links/rechts; aus jeder Weiche
  eine Teilordnung «Gleis a unter Gleis b» → keine ungewollte Kreuzung per Konstruktion; Gleise auf ganzzahlige Ebenen, Diagonalen mit
  einheitlichem Winkel, Weiche wahlweise waagrecht/schräg (Weichenharfen); weich: Höhe, dann Knicke/Diagonallänge, dann Breite. Würde
  Kreuzungen und Treppen strukturell lösen statt per Schalter. Offen: Grösse Bern/Basel (nicht geprüft), Perrons/Nummern als zweiter Durchgang,
  Anschluss an Regionalplan/Ports. Achse aus SBB/BAV-Kilometrierung (`linie-mit-polygon`) passt zu L1. Pilot = Schritt P0 (Daniel 6.12.).
- **Muster erkennen statt zuweisen:** Überholgleis, Schere, Stumpfgleis-Bündel, Abzweig im Graphen erkennen; heute 125 Typvorlagen von
  Hand (`typ_vorschlag.py` schlägt nur vor). Gehört zu N2 (unten).

## Aus dem Pilot SAT (Branch `pilot-sat`, zurückgestellt 12.12.2026, Daniel 21:08/21:18)
Der SAT-Kern wird zurzeit nicht übernommen. Bilanz (was funktioniert hat, was nicht) im README des Branches. Übertragbar:
- **Konzept Netzskelett + Bahnhofblöcke** (Daniel 12.12. 21:11/21:15): Netz zuerst als durchgehende Ein-/Doppelspur-Stränge mit Bahnhöfen
  als Punkten in gleichmässigem Haltepunkt-Abstand; Bahnhöfe als gerade Blöcke wie ihr Bahnhofplan darübergelegt, nach aussen nur geordnete
  Anschlüsse; fehlt Platz, wird die rechte oder linke Planhälfte quer zum Bahnhof verschoben («Raum einfügen»). Eine Linie darf den Block nach
  der letzten Weiche in 0°, ±30° oder ±45° verlassen (Bsp. Konolfingen: Hasle/Thun schräg nach oben/unten), damit kein S-Knick entsteht
  (passt zu REGELN 4.12). Drei getrennte Prüfstellen: Skelett (Reihenfolge/Seiten), Block (Bahnhofplan), Anschluss (Gleisfolge am Blockrand).
  Offene Frage: Schnitt, den eine Strecke schräg kreuzt (Schleife Baden–Wettingen–Killwangen–Mägenwil). Vorschlag: zuerst von Hand
  durchspielen (Wettingen–Würenlos–Killwangen, Konolfingen mit Hasle/Thun) – Daniel 21:15 «klingt gut»; Test ist Schritt **SK1** (12.12. 21:25).
- **Schnitte nach Ruhe aus dem Skelett** (Daniel 12.12. 21:24): Bahnhofsgrenzen nicht aus den Betriebspunkten in OSM, sondern ruhige
  Abschnitte (gleiche Gleiszahl, keine Weiche/Kreuzung/Abgang) als Stränge, alles dazwischen ein Block, Schnitt in der Mitte des ruhigen
  Stücks; «ruhig» nach gezeichneter Länge nach Stauchung (zu kurz → ein Block, wie Olten/Olten Hammer). Betriebspunkte nur für Namen und als
  OSM-Prüfung (Betriebspunkt mitten im Strang oder fehlend beim Block = Verdacht). Spurwechsel auf offener Strecke Mini-Block,
  Ein-/Doppelspurwechsel Strangart, Halt ohne Weiche Punkt mit Perron, Anschlussgleise bis 4–5 Gleise zum nächsten Block. Ersetzt Fenster-Overrides wie Hägendorf. Test: SK1.
- **Topologie-Holung des Piloten übernehmen** (Daniel 12.12. 21:22): Weichen mit Anfang/Ästen, Kreuzungen/DKW, durchgehende Strecke mit
  geradestem Ast, Querlinie > 30°, Perron-Zuordnung, Regionsumfang über SBB-Kürzel (`pilot/sat_layout.py` Stufen 1–2, `pilot/perrons.py`,
  `pilot/region_umfang.py`). Zuerst Vergleich mit dem alten Kern je T0-Inventurstelle (SK1), erst dann übernehmen. Grundlage für Skelett und Blöcke.
- **Zwischengeraden und Treppen in jeder Drehung messen**: `pilot/vergleich.ruhe` zählt nur waagrechte Stücke, in gedrehten Fenstern immer 0.
- **Planlänge je Bahnhof** als Mass (`pilot/vergleich.planlaengen`: erste bis letzte Weiche/Prellbock längs der Achse), Vorher/Nachher je Bahnhof.
- **Perrons als harte Bedingung** (`pilot/perrons.py`): Perron aus OSM/SBB finden (≥ 15 m ≤ 3,5 m neben dem Rand), Perronseite frei, Balken
  ≥ 84 px auf dem geraden Stück, Nummer SBB vor OSM – nie ein Perron auf einem Gleis, alle Perrons gezeichnet.
- **Spurwechsel als eine Schräge**: Weichenverbindung zwischen zwei Weichenästen und Gleis durch Kreuzungen als durchgehende Schräge statt
  Treppe (Wettingen); kürzte Bahnhöfe stark.
- **Region aus Korridoren**: Achse je Linie, Fenster auf der Achse, Strecken nach einer Stauchformel (60 + 90 · km^0,75 px), Gleisfolge vom Nachbarn.
- **Modell schrittweise ändern mit Startwert**: neues Modell startet von der Lösung des alten und wird nie schlechter.
- Reserveliste nach SK1 (15.12.2026, nicht umsetzen ohne Daniel): gleicher Haltepunkt-Abstand nur als Wunsch entlang einer Linie
  ohne Schleife (in Schleifen widerspricht er der Geografie, SK1 d); Nähte/Planhälfte verschieben (kein Vorteil gegenüber verteiltem Verzug);
  Netzskelett mit Blöcken als neuer Kern (Stränge durch fremde Bahnhöfe ungelöst); Schnitte nach Ruhe (ändert Fenster abgenommener Pläne, erst nach T0).

## Reserve: erst umsetzen, wenn nochmals Stolperer kommen (Daniel 24.11.2026)
Heute je mit einer Ausnahme gelöst. Erst angehen, wenn derselbe Fehler an einem weiteren Ort auftaucht.
- **Falsch getaggte Nebengleise erkennen** (V4g, Olten Hammer – Bornlinie, Hinweis lld9): OSM-Weg `service=siding/yard` mit Personenverkehr,
  Liniennummer eines Hauptgleises oder ≤ ~5 m neben einem Hauptgleis = Haupt-/Verbindungsgleis, als OSM-Verdacht melden. Heute REGELN 4.7 (`nebengleis_hand`).
  **Zweiter Ort (22.12.): Klosters Dorf Gl. 1** – Perrongleis mit `service=siding` (Ways 116881132, 1306876594), im Plan ein Stück dünn. Dieser Fall (keine Weiche dazwischen) ist seit 22.12. im Code (REGELN 1.24 d, Pin s0io); offen bleibt nur die allgemeine Erkennung mit Weichen (REGELN 4.7).
- **Werkstatt-Ausschnitte mit Perrons und Nummern** (T0 Chat 13, 22.12.): Olten (`olten.json` ohne Eintrag in `osm_bbox`) und die NE-Ausschnitte haben keine oder nur einzelne Perrons/Gleisnummern;
  mit frischem Ausschnitt und `gleisnummern.json` (Release `vorbereitung`) könnten die Hand-Perrons in Olten, Ins, Auvernier, Colombier, Corcelles, Cornaux, Marin, Chambrelien wegfallen (REGELN 1.17/1.20).
- **Gleisnummern der MOB** (T0 Chat 14, 23.12.): Chamby, Glion, Jaman, Rochers-de-Naye zeigen «?» (REGELN 1.20), weil OSM und SBB-Kanten nichts haben. Quelle suchen (atlas «traffic point»: Haltekanten aller Bahnen) oder Daniel nennt sie. Lenk: zwei Gleise am Perron, nur eines davon ist im Plan ein durchgehendes Gleis, darum noch kein «?».
- **Olten Gl. 60–62 auszeichnen** (T0, 24.12., Ausnahme e065): der Pfeil 864/302 bleibt, bis die Handlinien dort weg sind; dann nach REGELN 3.6 auszeichnen und die Ausnahme löschen.
- **Olten mit OSM-Perrons** (T0 Chat 14, 23.12.): liegen die Perrons im Ausschnitt, rücken am Westkopf zwei Gleise eine Ebene (`randstueck_lokal`), die 59 Handlinien gehen nicht mit und der Spurwechsel 4–7 endet lose. Erst mit «Olten Nord ohne Hand-Override» lösbar.
- **Randknoten am Planfenster** (H1g Hägendorf, 2.12.): Streckengleis-Way ohne Knoten bis hinter den Planrand fällt weg; heute je Bahnhof
  über das Fenster (`hagendorf_override.json` `s_max_fix`). Allgemeiner Randknoten änderte 8 abgenommene Pläne Olten – nicht umgesetzt.
- **Weiche in zwei Bahnhofplänen – Fenster des Nicht-Besitzers kürzen** (T0, 29.11.): Versuch Colombier/Boudry zurückgenommen, weil die
  Handlinien in px nach kürzerem Fenster nicht mehr passen. Erst mit Handlinien in Metern oder Colombier aus dem Code.

## Olten Nord ohne Handzeichnung (T0 Chat 11, 22.12.2026) – Test gemacht, nicht übernommen, Entscheid Daniel (zu REGELN 4.7)
- Test lokal: Override ohne `zeichnen` (59 Handlinien) und «sauber» nur mit Ortswissen (pax, platforms, pax_ways, abgang), alte und aktuelle OSM-Daten.
  Grundprüfung heute GG 13/GS 1/GE 0 · ohne `zeichnen` GG 23/GS 11/GE 8 · sauber GG 17/GS 11/GE 8 (aktuelle Daten GG 16).
- Brauchbar aus dem Code: Perronbereich Gl. 1–12 und grösstenteils der Westkopf (450 Bern noch mit 2 Gleisen auf falscher Ebene, Umweg Gl. 7/8).
- Nicht brauchbar: (1) 540 Aarau – die vier Gleise gehen nicht als Bündel weg, lose Enden, keine Niveautrennung zur 500; (2) Verzweigung 503/500 Basel/531
  hängt nicht zusammen (Verbindung endet lose); (3) Fächer Gl. 7–9 Ost: Gleise schneiden sich ohne Weiche. (1)+(2) sind dieselbe Ursache: zwei Linien,
  die im selben Planfenster über-/untereinander weggehen (Muster «Überwerfung»), kennt der Kern nicht.
- Zwischenschritt möglich: Handlinien nur noch für den Nordkopf, Westkopf aus dem Code.

## Offene Ideen
- Prellbock-Punkt an Nebengleisen der freien Strecke (`netz_lage.py`, r=2.4) ist fast doppelt so gross wie im Bahnhof (3.2·S), Beispiel La Neuveville (23.12.2026).
- **Bahnhöfe im Regionalplan nur in 15°-Schritten drehen** (22.12., Daniel «auf den Backlog»): heute freie Drehung je Bahnhof, die Strecke nimmt
  den Restwinkel. Messung v221: Streckenstücke auf 0/30/45/60/90° in Olten ~98 %, MOB ~94 %, Vereina ~81 %, NE nur ~50 % (Drehungen 129°, 142°, 165° …).
  Zuerst als Versuch nur NE mit Bild. Widerspricht REGELN 4.12 (Entscheid 23.11. «kein starres Winkelraster») – vor einer Umsetzung Daniel fragen.
- **Strecken-IDs im Regionalplan nach Linie filtern** (aus R5b, 2.12.): die ID-Schicht der Strecken (netz_lage `_GLW`) gruppiert alle
  Hauptgleise nahe der Strecke quer (Rothrist–Olten trägt auch 453-Ways). Vermutlich Ursache vieler GF-Befunde (ID1c) – zuerst dort prüfen.
- **Handgezeichnete Ausnahme-Knoten** (25.11., z. B. Zürich HB): sehr grosse Knoten als Handplan, den der Regionalplan wie einen
  Bahnhofplan einbindet (Ports, Verkettung, HT greifen weiter). Offen: Format, Prüfung gegen OSM.
- **Topologie in zwei Durchgängen** (7.11., Montreux Westende): einfache Erkennung, dann eine Plausibilitätsprüfung («ach nee»: Knubbel,
  Kreuzung ohne Struktur, viele kurze Ways) rechnet nur diesen Bereich mit feinerer Mustererkennung (Schere, DKW, EKW, Durchschneidung) nach.
- **Güterverkehr gegenüber OSM** (Daniel 25.12. 21:46: «für G Verkehr brauchen wir mal einen Lauf wie für die Autozugperrons, Änderungen
  gegenüber OSM»): in einem Durchgang alle Stellen sammeln, wo nur Güterzüge durchfahren und OSM anders markiert ist oder der Plan
  darum dünn endet, und mit Daniel festhalten (REGELN 1.21). Erster Fall: Oensingen, Solothurn – Balsthal. Noch kein Schritt.
- **Autoverlad als Perron mit Autosymbol** (Pin fuyq, 6.11.): Selfranga, Sagliains, Realp, Oberwald, Brig, Iselle, Kandersteg, Goppenstein.
- **Perron nie über Gleisen, überall** (25.12.2026, Rest aus Pins Runde 3): `perron_frei` ist nur in Linien-Regionen und nach «Stufe weg» an. Überall an
  ändert es Bern, Faoug, Gampelen, Kerzers, Môtiers, Riedbach, Serrières, Tüscherz, Niederbipp und Safenwil (Tüscherz besser, die andern noch nicht angesehen).

- **Reste aus T0 lose Enden B (23.12.2026):** (a) Basel Ost: vier Streckengleise 500/511 (B75–B78) teilen sich Ebenen, eines hat keinen
  eigenen Abgang; braucht ein paralleles Vierer-Bündel. Test «Abgänge einzeln» war nicht besser (Bern GS +1, HT3 +1). (b) Basel West: die
  Schrägen von Gl. 30/31 kreuzen die linken Enden von Gl. 5–11 und liegen gegenüber OSM vertauscht (31 über 30); Schrägen verschieben
  änderte nichts, es ist die Ebenen-Reihenfolge. (c) Bern: Hauptgleis 793916555 endet bei Weiche 509850956 statt Richtung 378143244
  weiterzulaufen. (d) Schilder «Linie …» weichen den Linien der seitlichen Abgänge nicht aus.
- **Reste aus T0 lose Enden C (23.12.2026):** (a) Basel 1790/309: die gerade Weichenstrasse rückt Weiche 1900400050 um 98 px über ihre
  Nachbarweiche 1900400046 hinaus; keine andere DKW als Anker hilft, die Kette müsste geteilt werden. (b) Bern 409/278 und 469/302: je Weiche
  nur ein Pfeil (Ursache A). (c) Giesshübel 255/200, 296/200: Gleise ins weggelassene Depot, kein Platz für den Pfeil (REGELN 1.14).
  (d) Les Avants im Regionalplan MOB (−3019/1005): noch nicht beurteilt.
- **Reste aus T0 lose Enden D (23.12.2026):** (a) Solothurn RBS: das Depot östlich (rund ein Dutzend Gleise) ist mit drei Pfeilen angedeutet
  (REGELN 3.6: grosse Anlage), auszeichnen nur auf Wunsch von Daniel. (b) Bern RBS liegt ganz im Tunnel, der Plan zeigt kein Portal.
- **Reste aus T0 lose Enden A (23.12.2026):** (a) Thun: zwei lose Enden in einem festen Handplan, den kein
  Workflow baut und den Daniel abgenommen hat; nur er entscheidet, ob daran etwas geändert wird. (b) Pfeile neben Hand-Linien (Olten,
  Neuchâtel) bleiben Pfeile, bis die Hand-Linien gelöscht sind (REGELN 1.14). (c) Giesshübel: der Pfeil am Gleis 19 liegt im Bahnhofplan
  unter dem Schild «Linie 713». (d) Basel/Bern (BB1): Basel 1790/309, Bern 409/278 und 469/302 offen.
- **Reste aus RG1 (25.12.2026):** (a) Oensingen: der direkte Weg Solothurn – Balsthal (410 – Gl. 65 – Gl. 45 – 412) bleibt
  dünn, REGELN 1.21 gilt (Daniel 25.12. 21:46: Personenverkehr läuft nicht durch, nur Güterverkehr); siehe «Güterverkehr gegenüber OSM».
  Übriges erledigt (REGELN 1.10, 2.12, 3.2, 4.7).
- **Reste aus RhB (26.12.2026, Region Vereina bis Samedan und Scuol):** (a) Filisur erledigt (REGELN 2.16); Samedan: das Gleis hinter
  der Drehscheibe (OSM 208973097) ist noch nicht angeschlossen, es bräuchte eine eigene Ebene neben dem Depot. (b) Prüfung Verkettung V3/S1/S2 kennt einen Halt
  zwischen zwei Bahnhöfen nicht (Davos Kongress/Eisstadion, Ftan Baraigla). (c) Preda und Davos Wiesen ohne Gleisnummern in OSM («?»).
  (d) Name Davos Frauenkirch steht weit vom Bahnhof, weil der Plan bis zum Anschlussgleis reicht.
  (e) Samedan Depot: der Anschluss der äussersten Gleise kreuzt zwei Abstellgleise, die in OSM daneben liegen (Reihenfolge quer, REGELN 2.5).
  (f) Samedan wirkt breit (Daniel 26.12. 22:29): unter Gl. 5 liegen 19 schmale Ebenen Depotgleise. Idee: Stumpen, die längs
  nebeneinander liegen, auf dieselbe Ebene legen; das wirkt auf alle Depots und braucht einen eigenen Vergleich.
  (g) Wiesen II, Bärentritt, Brail II: Tunnel mit weniger als 80 m Abstand zeichnet der Regionalplan als einen, darum fehlen die
  Portale dazwischen (10–60 m offene Strecke). So in allen Regionen.
  (h) 27.12.2026: Chur Wiesental zwei kurze Stümpfe mit Pfeil; Chur Gl. 37 rechts mit kleinem Buckel und Lücke vor dem Pfeil;
  Reichenau-Tamins Buckel im Gleis nach Disentis; Titel «Domat» statt «Domat/Ems».
- **Reste aus der Meterspur Biel – Ins (26.12.2026):** (a) Biel Gl. 11: das Tunnelportal liegt in OSM zwischen den beiden Weichen der
  Ausfahrt und wird nicht gezeichnet. (b) erledigt am 27.12. (Gleisnummern, REGELN 1.20).
- **Reste aus der Erweiterung Neuchâtel (27.12.2026, Kallnach–Lyss–Busswil und Payerne–Yverdon):** (a) Aarberg: die zwei linken Pfeile und die
  Verbindung OSM 168913868 liegen in anderer Reihenfolge als in OSM. (b) Brügg, Biel Mett und Madretsch nennen verschiedene Ziele derselben Strecke
  (Bern/Lyss), weil jeder Plan den näheren Zielort selber wählt. (c) Grandson und Yverdon: die Ränder der zwei Pläne überlappen leicht.
  (d) Mehrere Gleisnummern fehlen in SBB- und OSM-Daten («?»). (e) Gleise unter 100 m, die in OSM nirgends angeschlossen sind, fallen neu überall weg
  (REGELN 3.6), auch zwei echte: Davos Platz, Halle (OSM 116881115, 63 m), und Samedan hinter der Drehscheibe (208973097, 80 m). Sie kommen
  zurück, sobald OSM den Anschluss oder die Drehscheibe als Verbindung zeigt.
- **Reste aus RG2 (25.12.2026):** (a) erledigt am 27.12. (REGELN 3.6: lose Stücke unter 100 m werden nicht gezeichnet). (b) Killwangen: der Name des Knotenplans ist lang («Killwangen-Spreitenbach ·
  Heitersberglinie Ost · Killwangen West»); die Fortsetzung von Gl. 6 hat in OSM keine Liniennummer und trägt darum ein eigenes Schild «Dietikon».
  (c) erledigt am 25.12. (REGELN 1.4: die Doppelspur ist in Baden eng, der Versatz entfällt).
  (d) Baden Oberstadt: die zwei Nebengleise liegen in OSM noch über dem Tunnel der 710, im Plan enden sie vorher (Meldung OK1, 4 Mal).
  (e) Killwangen: der Pfeil des Gleises Richtung RB Limmattal (oben) zeigt gegen Gl. 6 (Meldung GP). (f) Der Knick der Linie Baden Oberstadt –
  Wettingen über dem Tunnel ist mit 94° spitz (Meldung GW), er hängt an der Lage von Mellingen.
  (g) Killwangen: das Ostportal des Heitersbergtunnels steht seit den Pins Runde 3 rund 30 px neben der berechneten Stelle (Meldung PT1/PT3, ungeeicht).
- **Reste aus RG4 (27.12.2026, Olten – Lenzburg, Killwangen – Brugg – Othmarsingen):** (a) Holderbank: die 640 macht zwischen Schinznach Bad und
  Holderbank einen Bogen. (b) Brugg: im Depotfeld zeigt ein Pfeil auf ein Nachbargleis, daneben ein kurzer Haken; das Anschlussgleis bei
  «Brugg Süd» (OSM 114807543) führt in dieses Feld und steht mit Pfeil und Prellbock einzeln da. (c) Othmarsingen Nord: zwei Anschlussgleise von je
  rund 350 m stehen als zwei Pfeile dicht nebeneinander. (d) Hunzenschwil: das gedeckte Gleis 24 (OSM 200195040) hat in OSM keinen Anschluss und
  steht einzeln da.
- **Reste aus der Abstandskontrolle (26.12.2026, REGELN 1.5 und 2.10):** (a) enge parallele Schrägen unter 6 px frei: Basel (1610/520, 560/412,
  1370/556, 804/362), Bern (792/146), Solothurn (1525/338); teils gewollt übereinander, einzeln ansehen. (b) Aarau 2805/189: Prellbock mit 3 px Luft, kein Platz.

### Reste aus kurze Gleise und lose Enden (1.1.2027, zu REGELN 3.6)
- Olten (Pin czsa, dahinter 477 m mit 2 Gleisenden) und Olten Ost (Pin hyat, 439 m mit 3 Gleisenden): neben Hand-Linien bleibt der Pfeil, bis die Hand-Linien gelöscht sind.
- Payerne links (Pin 1sq7, 175 m, 3 Gleisenden): das Gleis faltet sich an der Kreuzung zurück, ganz gezeichnet läge ein Prellbock auf Gl. 1. Bleibt Pfeil.
- Chernex (Pin 5ve1): drei Weichen auf 43 m, der Abgang liegt im Plan vor der Einmündung (Überstand 10 px). Reihenfolge der Weichen beim Entzerren.
- Egerkingen Süd (Pin 9tdb): gehört zum Gleisfeld Richtung Oberbuchsiten und Hägendorf, Pfeile beidseits sind richtig.

### Reste aus Knicke und Treppen (2.1.2027, zu REGELN 1.2, 1.8, 5.1)
- Neue Pins vom 2.1., mit dieser Fassung gelöst: nexn (Niederbipp Industrie), unze (Brugg). Noch nicht: m70j Oberbuchsiten (das Gleis steht am Pfeil rund 3 px über die
  Rundung hinaus, `_knubbel` erkennt das Ende nicht), 8cks Suhr (Bogen nach oben auf einem Weg mit Weiche), afxr Oensingen–Niederbipp (Nebengleis läuft auf der freien
  Strecke schräg zwischen zwei Abständen, statt mit einer Stufe), lo39 (Pfeil auf dem Gleis, zweiter Pfeil am selben Ort).
- Gexi: ein Haken des Brückensymbols berührt das innere Gleis leicht.

### Reste aus DKW und Pfeile (1.1.2027, zu REGELN 1.14, 2.4, 3.6)
- Biel (Pin rgid): die Anlage am Pfeil (Gl. 79, 95–99, Way 1222322701) auszeichnen und näher ans Streckengleis bringen; gehört zu den Ebenen in Biel (Pins 8v3x, r3fr).
- Olten (Pin 38fn): Pfeil mitten im Gleisfeld, bleibt neben den Hand-Linien.
- Samedan (Pin b7nn): die Ebenen von Way 208973122 und den Gleisen hinter Weiche 2192253500 sind vertauscht, die Schräge kreuzt zwei Gleise, die sie in OSM nicht kreuzt. Topologie, Reihenfolge der Ebenen.
- Solothurn (Pins r2n5 630417549, ub1o 630418277): an der DKW hängt im Plan ein fünfter Ast bzw. ein Knick; die Weiche daneben (630417576) gehört auf das Gleis hinter der DKW.
- Untervaz-Trimmis (Pin fb53, 2339746137): es ist eine DKW, OSM hat ihre beiden Bögen als eigene Ways (1176…218/219/220); der obere ist im Plan zusätzlich zum Symbol als Gleis gezeichnet. Kreuzungen mit solchen Bogen-Ways gibt es in der Schweiz rund 200, darum eigene Regel nötig.
- Suhr (Pin 61el): durchgehende Achse über Gl. 3 oder 4 (Güterbahnhof) statt Gl. 5.

## Gestrichene Schritte (Daniel 4.12.2026, V2a) – erst wieder als neuer Schritt von Daniel
- **V4d** NE ruhig + Nebengleise kürzen (Teile 1–4 erledigt v173–v176; Rest: lange Bahnhöfe kürzen, REGELN 4.5/5.9)
- **V5/V6** ein Lauf für alle Regionen / Netz West Neuchâtel–Biel–Solothurn–Olten
- **S2b** Konolfingen Gleisfeld West (Zielbild 18.11., Pins 2nht/gnmh/8tp8/wvq1), **S3** Aarau Zwischengeraden mit Weiche
- **R3a/R3b** Ausfahrt als Ganzes, Weichenwinkel mitdrehen + Reparaturpass
- **P2a/P2b** Perron-Modell im Code (Mittel-/Aussenperron-Pins Montreux, Klosters, Uetliberg), Bern und Basel aus dem Code
- **H1/H2** Hinweisrunden Solothurn, Konolfingen (Topologie-Pins dort sind Zeilen der T0-Inventur)
- **N1/N2** Fenster/Abgänge automatisch (Aarau), NE-Bahnhöfe wieder aus dem Code (Typvorlagen weg)
- **5** Montbovon und Prüflauf SBB-Bahnhöfe
- In T0 aufgegangen: F0–F3, M1, K, A2, R2, T-SZU2-Rest, Aarau West Linie 540 (Pins 64hb/8tuh); L1b ist Teil von L1; R4 durch E1 erledigt; V2 durch V2a.

## Basel, Gleis B54 (2.1.2027)
Seit den Bahndaten vom 2.1.2027 fehlt Gleis B54 (Way 102338419) in OSM; `bahnhoefe/basel/basel.json` enthält es noch. Der Plan ist unverändert gezeichnet, das Urteil meldet darum «Einmündung ohne OSM-Verbindung» (HT2), und der Lauf «seite» wird rot. Lösung mit BB1: Ausschnitt Basel aus den neuen Daten holen.

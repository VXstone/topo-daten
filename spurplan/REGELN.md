# Regeln für die Spurpläne

**Einzige Quelle seit 13.11.2026.** Das Doc «Regelwerk Spurpläne» (Stand 25.10.), die chronologische Fassung und die
Übergabe-Archive sind nur noch Geschichte (Git, Commit 3531393: `REGELN_ARCHIV_bis_2026-11-13.md`, `UEBERGABE_ARCHIV_*`): Anlass
und verworfene Ansätze stehen dort, gelten tut, was hier steht. Neue Entscheide von D. Eckenstein kommen **hier** an die passende
Stelle der Hierarchie (nicht unten anhängen), Datum ins Feld «seit».

## Wie dieses Regelwerk funktioniert

**Hierarchie (Ebenen).** Ein Plan entsteht aus der Grundform (Ebene 1) und den Mustern, die der Code im Ort findet (Ebene 2).
Was nur von der Grösse abhängt, regelt Ebene 3, das Zusammensetzen zur Region Ebene 4. Es gibt **keine Bahnhofstypen mit
eigenen Regeln** und **keine Regeln je Workflow**: jeder Plan wird mit demselben Code und denselben Regeln erzeugt
(Entscheid 13.11.). Ein Knoten ist ein Ort mit vielen Mustern plus der Grössen-Schwelle aus Ebene 3.

**Regel oder Wunsch.**
- **Regel** = hart. Hat eine Prüfung; ein Befund ist ein Fehler. Eine Code-Änderung darf eine Regel nie verletzen, auch nicht
  in abgenommenen Plänen.
- **Wunsch** = Gütemass (Ebene 5). Hat eine Messzahl, kleiner ist besser. Der Code **darf** Pläne verändern, um Wünsche zu
  verbessern – auch abgenommene –, solange keine Regel verletzt wird (siehe «Vergleich», Ebene 5).
- **Ohne Prüfung** steht «Sicht» (nur Sichtkontrolle durch Daniel) oder «fehlt» (Prüfung noch zu bauen).

**Grundprüfung als Sperre (G0, seit 18.11., Entscheid D. Eckenstein «nicht überschneiden, paralleler Abstand etc. sollten
funktionieren»).** `code/grundpruefung.py` prüft jeden Plan der Seite und den Prüfstand **nur auf dem gezeichneten SVG**
(ohne OSM-Zuordnung): **GS** Schnitt ohne DKW-Symbol, OSM-Kreuzungsknoten oder Niveautrennung (2.4/2.5) · **GG** Gleis auf
Gleis, das ein Gleis verdeckt (0.1; **Eichung 30.11., Daniel: deckend übereinander ist kein Fehler, solange kein Knubbel
entsteht** – 17 von 20 gemeldeten GG-Stellen waren fürs Auge ok; GG soll nur noch Knubbel zählen, Umsetzung offen) · **GQ** Querabstand nach gemeinsamem Knick ≠ davor (1.15/2.7) · **GP** Pfeil nach innen
oder auf ein Nachbargleis (1.14) · **GW** Knick oder Abgang ≥ 80°/75° (0.4/1.2) · **GT** Treppe (5.1) · **GE** loses Gleisende (1.30, seit 24.11.; Perronbalken der Halte im Regionalplan `data-perron` sind kein Gleis, seit 1.12.). Stand der Pläne in
`grundpruefung_basis.json`; bekommt ein Plan einen **neuen** Befund (Zahl je Regel steigt), wird der Workflow `seite` rot.
«Sauber / kreuzt nichts» wird nur mit dieser Prüfung gemeldet, nie nach Augenschein.

**Hauptgleis-Topologie als Sperre (HT, seit 18.11., Entscheid D. Eckenstein «Hauptgleise Weichen die weg gehen, Hauptgleise
Topologie immer korrekt, sprich korrekte Seite weg und korrekte Fahrwege»).** Prüft jeden Plan aus Code über sein Netzmodell
gegen OSM, nur wo ein Hauptgleis (grün, 1.21/1.24) beteiligt ist: **HT1** OSM-Weiche am Hauptgleis ohne Abzweig im Plan (= VB1)
· **HT2** Abzweig am Hauptgleis im Plan ohne OSM-Weiche, z. B. Schere statt zweier Spurwechsel (= VB2) · **HT3** Gleis an
der falschen Weiche angebunden (= VC1) · **HT4** Abzweig zur falschen Seite (links/rechts in Fahrrichtung des Hauptgleises,
2.1) · **HT5** Fahrweg falsch: die Menge der Fahrwege zwischen den Enden der Hauptgleise (Abgänge, Perrongleise, Gleisenden;
ohne Richtungswechsel an einer Weiche) im Plan ≠ OSM; dazu ein Gleis, das im Plan am Planrand endet, obwohl es in OSM im Plan
weiterläuft (künstlicher Schnitt, z. B. Achsknick Giesshübel). Code `code/hauptgleis.py` (seit 18.11.): Fahrweg-Regel an jedem
Knoten in Plan und OSM gleich – Äste nach der Hauptrichtung in zwei Seiten, Wechsel nur auf die andere Seite; Kreuzung ohne
Weiche nur geradeaus; DKW-Symbol = ein Knoten. Prüffälle `hauptgleis_faelle/` (Giesshübel, Spurwechsel fehlt, Schere, falsche
Seite; je 0°/90°), Selbsttest in `seite` und `pruefstand`. Ziel ist **0** in jedem Plan; bis dahin Ausgangsstand als Basis
(`hauptgleis_basis.json`), jeder **neue** Befund macht `seite` rot (wie G0). Berichte nennen G0 **und** HT. Zielbilder von Hand (ohne Netzmodell) nur aus der
Weichenfolge je Hauptgleis aus OSM, die Liste wird mitgegeben. **Netzmodell = gezeichneter Plan (seit 21.11., V4c):** zeichnet
die Typvorlage den Bahnhof neu (`vorlage.py`), legt sie auch `<key>_netz.json` auf ihre Zeichnung – OSM-Weichen eins zu eins an
den Abzweig der Vorlage (Reihenfolge längs bleibt), übrige Knoten über Abgänge/Gleisnummern abgebildet, OSM-Verbindungen
zwischen zwei Weichen, die der allgemeine Lauf nicht zeichnete (Spurwechsel), ergänzt; Lauf-Fassung bleibt `<key>_netz_lauf.json`.
Sonst misst HT die alte Lage (Paar HT1+HT2 = Messartefakt). Liegt der Planrand genau auf einer Weiche, die die Vorlage zeichnet
(Netzmodell `vorlage.gezeichnet`), zählt das Stück zwischen zwei Abgängen zum Plan (sonst ausserhalb, Tecknau). Prüffälle `vorlage_gummenen`, `vorlage_saint_blaise_cff`. **Seit 22.11. (V4e):** Weichen werden der Vorlage **je Gleis** reihenfolgetreu zugeordnet (Ebene der Weiche ↔ Ebene des Abzweigs), nicht über alle Gleise zusammen – Weichen auf verschiedenen Gleisen dürfen längs anders liegen als in OSM (Tüscherz); ein Perrongleis aus mehreren OSM-Stücken ist im Plan über jede grüne Kante erreichbar, auf der die Mitte zweier seiner Knoten liegt (gleiche Gerade wie das Ziel; Bevaix Gl. 652, Auvernier, Däniken). Prüffälle `vorlage_bern_brunnen`, `vorlage_tuscherz`.
**Seit 22.11. (V4e Teil 3):** Abgang ohne Richtung nach aussen (`aus_ll` fehlt, Planrand genau auf einer Spurwechselweiche):
aussen = vom Schwerpunkt der Plan-Knoten weg – sonst galt der Spurwechsel selbst als Fahrweg Abgang ↔ Abgang (Le Landeron,
Gorgier, Riedbach). Im Netzmodell der Vorlage bleibt die Knotenfolge je Gleis wie im Lauf (Knoten hinter einer Weiche nicht
vor ihr; Gorgier Gl. 512, Bevaix Gl. 662); ein künstlicher Knoten, an dem der Lauf ein totes Nebengleis aufs Streckengleis
führte, wird aufgelöst (OSM ohne Verbindung; Grandson, Riedbach, Tüscherz). Wo die Ebene des Laufs nicht zur Vorlage passt,
legt der Zusatz `weichen: [[osm, x, y]]` die OSM-Weiche an den gezeichneten Abzweig (Gorgier Anschlussring, Tüscherz,
Zihlbrücke), `abgaenge_knoten` die OSM-Knoten der Abgänge je Seite (Zihlbrücke: Lauf kannte nur einen Abgang Ins). Anschluss `gegen` (innen, läuft aber nach aussen; T-Stumpen zum Bahnhof = Zurücksetzen): Riedbach, Daniel 22.11.
Prüffälle `vorlage_le_landeron`, `vorlage_gorgier_saint_aubin`, `vorlage_riedbach`, `vorlage_zihlbruecke_0`. **Hand-Linien (`zeichnen`, seit 22.11.):** `vorlage.py --weichen` legt auch dort das Netzmodell auf die Zeichnung
(`zeichnen.weichen: [[osm, x, y]]`) und ergänzt OSM-Verbindungen zwischen zwei Weichen, deren Ways die Hand-Linie ersetzt
(`weglassen`/`zeichnen.weg`; Cornaux, Travers). Messung: ein Ast mit geradem Vorstück auf dem Gleis ist ein Abzweig (Richtung
auf 30 px, Onnens); Abzweige < 7,5 px zusammen; Teilungspunkte der Plan-Linien aus allen Berührpunkten, kurze Verbindungsstücke
sind kein Doppel (Murten); Gleisziel = Gleismitte; OSM-DKW als Weichenpaar gezeichnet ist kein VB2 (Chambrelien, HT5 prüft die
Fahrwege). Prüffälle `zeichnen_chambrelien`, `zeichnen_murten`, `zeichnen_cornaux`, `zeichnen_onnens_bonvillars`.
**Seit 22.11. abends (V4e Neuchâtel/Vauseyon):** `vorlage.py --weichen` läuft auch im Workflow `plaene` (`lauf.py`, Pläne mit
`zeichnen.weichen`/`netz_ergaenzen`); eine Kette endet auch an einer Kreuzung (OSM-DKW = Kreuzung + 4 Weichen, DKW 58).
Messung: an einer Kreuzung heisst geradeaus der Way, der in OSM die Fortsetzung ist (alle Ways am Knoten paarweise, am geradesten
zuerst; flache EKW 109 ≈ 6°); mehrteiliges Perrongleis zählt die nächste Kante **auf seiner Geraden** (Neuchâtel A15); eine
Bogenweiche einer OSM-DKW (≤ 30 m neben der Kreuzung) unter einem DKW-Symbol ist gezeichnet (kein HT1); ein nach Regel 1.16 (R39b)
angedeuteter Stummel ist kein Abzweig (Netzmodell `angedeutet`, Vauseyon). Prüffälle `zeichnen_neuchatel`, `neuchatel_vauseyon`. EKW (Symbol mit **einer** Klammer, REGELN 2.4): im Plan nur geradeaus und die eine Bogenfahrt zwischen den Ästen des Klammerwinkels
(Neuchâtel EKW 109, Hinweis Daniel 22.11.: «EKW-Symbol, sonst sieht man nicht, dass von Ins abgebogen werden kann»); OSM-Bogenweiche mit 3 Armen zählt für VA2 als EKW.
**HT auf den Regionalplänen (HT-R, seit 25.11., Entscheid D. Eckenstein «Gleise auf OSM-Ways zurückführen, jede Linie kommt
mit Pfeil an, Kreuzung nur mit OSM-Grund»; Testfall Region SZU v185: 713 über das Depot Giesshübel, 717 fehlte).** Der Inhalt der
Bahnhofsgruppen ist im Bahnhofplan gemessen (4.11 «Regionalplan wie Bahnhofplan»); im Regionalplan zählt, was er selbst zeichnet:
**HT6** Linie kommt nicht an – ein Abgang eines Bahnhofs (Netzmodell `abgaenge`, in die Regionlage transformiert) hat weder eine
Strecke noch einen Pfeil mit Beschriftung, oder eine Linie der Region endet lose (kein Abgang, keine andere Linie, kein Prellbock,
keine Beschriftung) · **HT7** Kreuzung ohne OSM-Grund – eine Linie der Region schneidet ein gezeichnetes Gleis (Bahnhofsgruppe oder
andere Linie), und die OSM-Ways kreuzen sich nicht. Zuordnung Plan → OSM: Linienstücke werden zu Ketten verbunden; eine Kette mit
Abgängen an beiden Enden = kürzester Weg im OSM-Gleisnetz zwischen den Abgangsknoten (service-Ways dreifach gewichtet), Gleis einer
Bahnhofsgruppe = Way aus dem Netzmodell (seit 2.12., R5b: jedes Gleis ≤ 6 px zählt, nicht nur das nächste – Kreuzung an der Grenze zweier Stücke; ohne Gleis ≤ 6 px eines bis 15 px, wenn OSM dort kreuzt); nur ohne direkte Zuordnung reicht eine OSM-Kreuzung (railway_crossing oder Schnitt ohne
gemeinsamen Knoten = Brücke/Tunnel) im Umkreis 80 m. Ineinanderlaufen unter 12° (Ausrundung an der Weiche) ist kein Schnitt; der
Stummel nach 4.12 (Strecke beginnt an der Weiche) zählt als Anschluss. Code `code/hauptgleis_region.py`, aufgerufen von
`hauptgleis.py --alle` für jeden Plan `region*` ohne eigenes Netzmodell; Basis-Abschnitt wie die Bahnhofpläne. Prüffall
`hauptgleis_faelle/region_szu_v185` (Netzmodelle im Ordner `_netz/`). Netzmodell = gezeichneter Plan auch an Weichenstrassen
(seit 25.11.): erreicht eine Nebengleis-Weichenstrasse das Hauptgleis schon vor der Weiche und läuft auf ihm bis zur Weiche, legt das
Netzmodell die Weiche an den gezeichneten Abzweig, wenn dazwischen keine andere Weiche am Hauptgleis liegt (Giesshübel 1263316902;
`spurplan_schema` cfg `netz_abzweig_gezeichnet`, Plan unverändert).

**Ein Ort je Weiche und Topologie-Inventur (HT8, seit 29.11., Entscheid D. Eckenstein «alles nur an einem Ort der Wahrheit,
Topologie als oberstes Gebot», Schritt T0).** Jede OSM-Weiche (railway=switch) an einem Hauptgleis oder Spurwechsel der Region
hat **genau einen Ort**: Bahnhofplan X (Netzmodell `weichen_osm.im_plan`, ohne Netzmodell: zwei ihrer Ways in `ports.ways`;
seit 16.12. (TG1 Teil 4): die vier OSM-Weichen einer DKW nach E3 (`DKW_AUTO`) stehen in `weichen_osm` und gelten als gezeichnet, wenn
der DKW-Knoten gezeichnet ist (Montreux); `region_olten_lauf.py` holt das Netzmodell auch für Pläne aus dem Workflow «plaene»
(`repo_bahnhoefe`, Neuchâtel) und für Varianten (Kerzers) in den Arbeitsordner – vorher zählten diese Pläne nur über `ports.ways`)
**oder** Strecke A–B (was `netz_lage.py` auf der freien Strecke zeichnet). Eine Funktion für beides: `code/topologie_orte.py`;
`netz_lage.py` zeichnet auf der Strecke keinen Spurwechsel und kein Nebengleis, von dem eine Weiche schon in einem Bahnhofplan
liegt (vorher entschied darüber das Planfenster `<plan>_fenster.json`, das Hand-/Repo-Pläne nicht haben – Neuchâtel–Vauseyon
doppelt, Hinweis u8yd; Aarau–Däniken/Abgang 650 je 5–10 doppelt). Register und Befunde je Regionalplan: `code/topologie_register.py`
(Eingang `<NAME>_freie_strecke.json` aus `netz_lage.py`): **HT8a** Weiche an zwei Orten (zwei Bahnhofpläne, oder Plan und
Strecke) · **HT8b** Weiche an der gezeichneten Strecke (≤ 40 m, gleiche Liniennummer) an keinem Ort, auch «weggelassen»/«unsicher»
· **HT8c** Spurwechsel von Hand (Lage `xo_manuell`) ohne OSM-Weiche · **HT8d** Spurwechsel geteilt: seine zwei Weichen an
verschiedenen Orten (Planrand schneidet ihn) · **Knoten-Weiche** (seit 1.12.): eine Weiche, an der sich zwei gezeichnete Strecken an einem Abzweig-Knoten trennen (≥ 3 Hauptgleis-Ways, ≥ 2 Strecken des Knotens, Gleis zugeordnet bis zur nächsten Weiche, keine Spurwechsel-Verbindung, ≤ 600 m), hat den Ort «knoten:…» (Rothrist Ost 331918720, Aarburg Süd 331919008 – vorher fälschlich HT8b) · **HT9** Reihenfolge längs der Strecke (seit 1.12., REGELN 2.1): Weichen der freien Strecke (Lage aus der ID-Schicht) und Knoten-Weichen an ihren Enden in derselben Folge wie in OSM; eine Weiche > 15 m ausserhalb der Strecke ist an der falschen Strecke gezeichnet; bis zur Eichung «ungeeicht» (Kopf «AS»). **Topologie-Inventur** (`code/topologie_inventur.py`, Workflow `seite`, Karte
«Topologie-Inventur»): alle Stellen aller Pläne mit GS, HT7 (Kreuzungen), GG, HT8, HT1–HT6, GE – **absolut, ohne Basis**; offen,
bis behoben oder von Daniel als Ausnahme bestätigt (`spurplan/topologie_ausnahmen.json`, Schlüssel der Zeile, Grund, Datum).
Solange sie nicht leer ist, kein anderer Schritt (CLAUDE.md Punkt 6). **Die Inventur sperrt die Veröffentlichung nicht** (Entscheid
D. Eckenstein 30.11.: «sonst seh ich ja nicht, was der Code macht»): G0/HT bleiben «kein neuer Befund» mit Vorschau-Karte (W0);
auf der Karte steht dann der Link «Es gibt eine Alternative – hier klicken» zur Vorschau und zurück (`seite.html`). **Claude-Pins**
(30.11.): Stellen, die Claude Daniel zeigen will (behoben – bitte ansehen, offene Inventur-Zeile, Frage), setzt Claude als Pin in die
Sammlung `feedback` mit `von: "claude"` (violett, Marke «Claude»); Daniel setzt sie auf erledigt wie seine eigenen. Lage einer
Weiche auf der Strecke im Register: Anteil längs der OSM-Strecke auf die gezeichnete Linie übertragen (`freie_strecke.json` `px`).

**OSM-IDs im gezeichneten Plan (ID, seit 30.11., Entscheid D. Eckenstein «wir kommen doch langsam nicht mehr dran vorbei, dass du
weisst, welches gezeichnete Element welches OSM-ID-Element ist», Schritt ID1).** Jeder Plan trägt am Ende eine **unsichtbare
Schicht** `<g class="osm-ids">` (`code/osm_ids.py`, cfg `osm_ids`, Standard an): je gezeichneter Gleisabschnitt eine `polyline`
mit `data-w` (OSM-Way; Handlinie `data-hand`: Ways ihrer Knoten), `data-gl` (Gleisnummer), im Regionalplan `data-r` (Strecke A|B)
und `data-ebene` (Spurwechsel/Nebengleis der freien Strecke; `strecke` = Streckengleis mit `data-w="S"`, noch nicht je Gleis –
die Ways der Strecke stehen in `<NAME>_freie_strecke.json` `strecken[].ways`); je Weiche/Prellbock/Kreuzung eine `ellipse` mit `data-n`, `data-t`. **Die Zeichnung ändert sich nicht**
(Schicht ohne Farbe; Punkte nur mit Komma getrennt, damit Ausdehnungs-Muster sie nicht zählen; geprüft: alle Pläne Olten/NE
ohne Schicht byte-gleich). Ein Codeweg: Bahnhofplan `spurplan_schema.py` (fertige Linien abschnittsweise dem Gleisstück
zugeordnet, aus dem sie gezeichnet wurden, ≤ 7 px, auch Abgänge/Stummel/Handlinien), Regionalplan = Schichten der Bahnhofpläne
(in `g[data-st]`) + freie Strecke `netz_lage.py` (Ways wie im Register HT8). Feedback-Seite: Klick nennt Gleis/Weiche mit OSM-Link,
der Hinweis speichert sie (`punkte[].osm`), der Pin wird bei jedem Öffnen auf dieses Gleis gelegt. Messung `osm_ids.py <plan.svg>`:
Länge mit ID / nur Strecke / ohne ID, Knoten mehrfach (= HT8a über IDs). **Seit 30.11. abends (ID1b):** Typvorlagen
`vorlage.py` tragen die Schicht aus dem auf den Plan gelegten Netzmodell (`osm_ids.aus_netz`; Endstück ohne OSM-Knoten bis
Planrand/Prellbock gehört zum Gleis davor, eine gezeichnete Linie ohne Weiche ist ein Gleis); `kreuzungsbahnhof.py` legt die
Schicht mit den Ästen um (Mitte ohne ID); Streckengleise im Regionalplan je Gleis (`data-ebene="streckengleis"`: gezeichnete
Gleise und OSM-Ways quer zur Strecke geordnet, Ways längs überlappend); kurze Einschübe ≤ 12 px an Kreuzungen gehören zum
Gleis davor/danach. **Prüfungen auf IDs** (`osm_ids.py --alle`, Workflow `seite`, Ordner `osm_ids/`): **GS** = zwei
gezeichnete Gleise kreuzen sich (nicht am Linienende, nicht an einer weissen Lücke) und ihre Ways haben keinen gemeinsamen
OSM-Knoten – oder der gemeinsame Knoten liegt > 15 px von der Kreuzung (Verbindung anderswo) – oder OSM trennt sie im Niveau,
der Plan zeichnet aber keine Lücke (Einmündung: die Linie läuft ≥ 3 px bis zu ihrem Ende auf der anderen – die Schicht rundet auf ganze px, seit 1.12.); **HT8a** = derselbe Weichenknoten mehrfach in der Schicht. Die Inventur nimmt GS je Plan
aus den IDs, wo die Schicht ≥ 90 % der Gleislänge trägt (sonst G0). **Fehlt noch:** feste Pläne (Basel/Bern/Thun,
Referenzen). **Seit 6.12. (ID1c):** offene Pins hängen an IDs (`punkte[].osm`, 60 von 63; Solothurn 2 ohne ID-Linie, 1 Gleis nicht
mehr gezeichnet). `code/id_topologie.py` (Workflow `seite`, Ordner `id_topologie/`, nur Bericht) misst **GG** als Knubbel (GGk Kappe
eines einmündenden Gleisendes sichtbar neben dem Gleis, GGv versetzt aufeinander; genau deckend zählt nicht) und **HT1–HT5** an jeder
Berührung im Plan aus den Ways beidseits (HT1 Weiche mit allen Ästen gezeichnet ohne Abzweig, HT2 Einmündung ohne OSM-Verbindung ≤ 60 m,
HT3 an falscher Weiche, HT4 Seite, HT5 Fahrweg über die Weiche = Ast + Richtung ab dem Weichenknoten); **GF** (Stoss Bahnhofplan →
Streckengleis, in OSM nicht geradeaus verbunden) nur Bericht. Stand v204: GG 28 (alt 119), HT1–5 57 (alt 280), GF 65. **Seit 7.12. (Daniel: «topologische Korrektheit, nicht jedes Gleis-Meter-Element wiederfinden»):** HT2, HT3 und HT5
prüfen die **logische Verbindung**: kein Fehler, wenn man in OSM von der einmündenden Linie (auf ihr zur Stelle hin, Start bis 300 m)
ohne Spitzkehre (≤ 45° je Knoten) innert 300 m auf die Linie kommt, in die sie im Plan mündet – über beliebige, auch gezeichnete
Weichen (`fahrbar`); bei HT2 zählen alle Ways der beiden gezeichneten Linien ±60 px. Die einmündende Linie wird über 4–18 px gelesen
(an der Weiche ist die ID-Schicht unscharf). Laufen an einem Punkt mehrere Linienenden zusammen, führt A auf die geradeste weiter
(`_anderer_partner`). HT5 liest dazu beide Linien als Ganzes (A 60 px zurück, B 60 px auf der Weiter-Seite) und gilt als verschmierte ID-Schicht,
wenn B an der Weiche endet, im Plan aber beidseits steht. Wirkung auf v204: HT1–5 57 → 19. **Seit 16.12. (TG1 Teil 3, Verbindung nach
OSM-Knoten):** Streckengleise im Regionalplan, die zwei Bahnhofsabgänge verbinden, tragen die Ways des OSM-Fahrwegs zwischen den beiden
Abgangs-Ways (`netz_lage.py`, Durchgang `osm_ids.osm_durchgang`: gemeinsamer Knoten, Arme ≥ 120°; ohne Ways der Bahnhofpläne); ohne
solchen Fahrweg bleibt die Zuordnung quer zur Strecke (ID1b). HT wählt bei mehreren gemeinsamen Knoten die im Plan gezeichnete Weiche
(Läufelfingen); eine Einmündung, deren Linie in OSM geradeaus weiter die andere Linie ohne gemeinsamen Knoten kreuzt (Brücke/Tunnel,
Rothrist 453), ist die gezeichnete Kreuzung, kein HT2. Zeichnung unverändert. **Messlatte (Daniel 7.12., «wieso soll ich
abgenommene Bahnhöfe nochmals begutachten»):** Was Daniel abgenommen hat, gilt. HT1/2/3/5 aus `id_topologie` zählen in Inventur und
Urteil (`topologie_inventur.py --idtopo`, `urteil.py` HT_ID); eine solche Zeile in einem abgenommenen Bahnhof ist ein
Messfehler-Kandidat für Claude (`urteil.json` «messlatte», Prüfung anpassen, Daniel nicht fragen) – ausser sie ist neu in einem
geänderten Plan, dann «falsch» wie jede Zeile. Stellen ausserhalb abgenommener Bahnhöfe zeigt Claude als eigene Pins im Plan (kein
Ausschnitt-Prüfbogen mehr). HT4 (Seite des Abzweigs) bleibt Bericht (kein harter Fehler, 22.11.).
**Eichung 6.12. (Artefakt «Topologie-Eichung», DB `urteile` i001–i055):** GG-Knubbel 20/20 Fehler, nicht gemeldet 4/5 ok → **GG zählt**
(seit 6.12. spät in Inventur und Urteil statt G0-GG: `topologie_inventur.py --idtopo`, Regeln GGk/GGv geeicht in `urteil.py`). Fahrwege HT1–5: Daniel «seh ich nicht ohne im Plan nachzuschauen –
anderer Fehlertyp, der nicht ins Auge fällt»; Fehler nur, wo daneben etwas anderes sichtbar ist (HT4 2/2, je 1× Pfeil aufs Gegengleis,
nicht ausgerundet) → mit dem Auge nicht eichbar. **Entscheid Daniel 6.12. (Option C):** HT1–5 werden gegen OSM geeicht – je Stelle Planausschnitt und OSM-Ausschnitt mit
markierten Ways/Weiche nebeneinander, Daniel tippt «stimmt / Messfehler / egal»; was sich als echt erweist, zählt in Inventur und Urteil,
Fehlerarten mit überwiegend Messfehlern bleiben Bericht. Eichungsseite: `code/ht_eichung.py` (Plan- und OSM-Ausschnitt je Stelle, gedreht wie der Plan; DB `urteile` h001–h057). Kreuzungen aus IDs 2/5.

**Gefundene Fehler zählen im Urteil (AS, seit 1.12., Entscheid D. Eckenstein «ich will, dass Prüfungen auch das machen, was du
schreibst»; Anlass Rothrist–Born: HT2/ID-GS fanden die fehlende Unterführung, die Regression sagte «vermutlich besser»).**
`code/urteil.py` (Workflow `seite`, nach der Inventur, Ordner `urteil/`): (1) **Urteil je Plan absolut aus der Inventur:** hat ein Plan
eine offene Zeile einer geeichten Fehlerart (Kreuzungen GS/HT7, lose Enden GE, Weichen-Orte HT8a–d; Eichung T0b) oder einen Pin
Daniels, heisst er in Regression und Karte «Topologie offen: n» – nie «vermutlich besser/gleichwertig/schlechter?»; das Zahlen-Urteil
steht nur noch als Text dahinter. GG und HT1–HT6 stehen als «ungeeicht» daneben (+n), bis ID1c sie neu eicht. (2) **Neue Zeile =
falsch:** eine geeichte Zeile, die gegen die veröffentlichte Inventur (`veroeffentlicht.json`) neu ist, in einem Plan, dessen
Zeichnung (ohne ID-Schicht) sich geändert hat, macht den Stand **nicht veröffentlichbar** (`urteil.json` veroeffentlichbar=false,
Schritt «Sperre AS» rot, Karte «falsch: n neue Topologie-Zeile(n)», Untertitel «AS: NICHT veröffentlichen»). Die Code-Änderung wird
zurückgenommen oder behoben, nicht nur gemeldet. **Verankerte Tests (seit 2.12., R5b, Daniel: «data-hand = 0 als Test verankern»):** `spurplan/tests_plaene.json` (`osm_kreuzungen.py --tests`, `urteil.py --tests`): ein nicht bestandener Test (heute Rothrist ohne Handlinien im Bahnhof- und Regionalplan, Rothrist Lücke wie OSM-Ebene, REGELN 2.5) macht den Stand ebenso nicht veröffentlichbar. Vor jedem Veröffentlichen: `python3 spurplan/code/urteil.py --freigabe <commit auf
ergebnisse>` muss «veröffentlichbar» sagen. Neue Zeile bei unveränderter Zeichnung = «neu gemessen» (Prüfung geändert); Zuordnung
alt↔neu über OSM-Ways/Weichen/Pin, sonst Plan + Regel ≤ 30 px. Dies ergänzt den Entscheid 30.11. («Inventur sperrt nicht»): der
bekannte Bestand sperrt nicht, eine **Verschlechterung** durch Code schon. (3) **Abgenommene Bahnhöfe:** jede offene Zeile wird ihrem
Bahnhof zugeordnet (Bahnhofplan: der Plan; Regionalplan: `data-st` der nächsten Linie der ID-Schicht ≤ 15 px); die Karte des
Regionalplans nennt «abgenommen mit offener Topologie: Bahnhof n», eine neue falsche Zeile dort heisst «abgenommen wird falsch».
Vergleich mit der Fassung der Abnahme selbst auf IDs erst für Abnahmen nach dem 30.11. (ältere Fassungen ohne ID-Schicht).
Selbsttest `urteil.py --selbsttest` im Workflow.

**Sperren gegen Ausufern (SP, seit 4.12., Entscheid D. Eckenstein «wie stellen wir sicher, dass das nicht wieder in Schritt
nbcdex ausufert?», CLAUDE.md Punkt 7).** Fahrplan nur in `spurplan/schritte.json` (höchstens 1 «in Arbeit», höchstens 7 offen;
neue Schritte nur mit Daniels Datum; je Schritt die Pläne, die sich ändern dürfen). `code/regeln_lint.py` (Workflow `regeln`, vor jedem
Push) vergleicht `code/schalter_inventur.py` mit `spurplan/sperren_basis.json` (Stand 4.12. = Altlast): **S1** neuer Schalter ohne Regel ·
**S2** Schalter nur in einem Plan an/aus ohne Zeile in Abschnitt 6 «Schalter je Ort» · **S3** mehr Handlinien (`zeichnen.linien`) ·
**S4** mehr Override-Schlüssel je Plan · **S5** mehr Ausnahmen (HT, Topologie, OSM) · **S6** offener Schritt in der Übergabe ohne
Eintrag in schritte.json. Zahlen dürfen nur sinken; sinkt eine, wird die Basis im selben Commit gesenkt; erhöhen nur mit Daniels Datum
(Feld «erhoeht»). `code/urteil.py` sperrt die Veröffentlichung (wie AS), wenn sich ein Plan ausserhalb der Liste des Schritts «in Arbeit»
ändert (**SP1**), ein geänderter Plan in G0 oder HT eine höhere Zahl je Regel hat als die veröffentlichte Fassung (**SP2**) oder mehr
gezeichnete Handlinien (`data-hand`) als die Basis (**SP3**). Freigabe einer solchen Stelle nur durch Daniel: Feld «freigegeben» des
Schritts (Plan, Grund, Datum). Die Karte **«Schalter-Inventur»** zeigt jede nur-hier-Stelle mit Bild; Daniel tippt «überall» oder
«Ausnahme (Grund)»; erst eine Antwort ändert Code oder Abschnitt 6.

**Bahnhofregister und Sperre «veraltet» (VR, seit 20.11., Entscheid D. Eckenstein «Regionen harmonisieren, OSM-Fehler
erkennen»).** Jeder Bahnhof steht **einmal** im Register `spurplan/netz/bahnhoefe.json` (Schlüssel **SBB-Abkürzung**, dazu
BPUIC, atlas-Koordinaten, OSM-Station, Linien, Regionen, Pläne mit Quelle/Workflow); Code-Commit und Fingerabdruck je Plan
stehen in `ergebnisse/seite/register/register.json`. Erzeugt `code/bahnhofregister.py` in jedem Lauf `seite` aus der Seite,
den Dienststellen (atlas) und den Betriebspunkten (Release «vorbereitung»). Teile desselben Orts (Abzweig, cul-de-sac, ≤ 1 km)
zählen zum Plan. **Sperre VR:** ein Plan aus Code, dessen Bau-Commit den letzten Commit unter `spurplan/code/` nicht
enthält, macht `seite` rot (Linien-Regionen: `regionen` rechnet bei Code-Push alle Regionen; solange `plaene`/`regionen`
noch laufen, nur «wartet»). Bewusst feste Pläne (NE fest seit 21.10., Basel/Bern, Referenzen) stehen in
`netz/veraltet_basis.json` und fallen mit V4/N2/P2b weg. Selbsttest (alter Commit → rot) im selben Schritt. **OSM-Verdacht**
(nur Befund, Karte «OSM-Verdacht und Herkunft» im Werkzeugkasten): **OA** OSM-Station > 150 m vom atlas-Punkt · **ON** Name
weicht ab (ohne Kantonskürzel/St./Ortsvorsatz) · **OR** Abkürzung ≠ `railway:ref` · **OU** BPUIC ≠ `uic_ref` · **OL** Linie
der SBB-Betriebspunkte nicht unter den OSM-Linien im Plan · **OG** SBB-Gleis mit Perron ohne Perron-`ref` in OSM (SBB gilt,
1.C) · **OK** keine OSM-Station · **OB** Betriebspunkt im Perimeter (Vieleck, 4.10) ohne Plan · **MF** Bahnhof an mehreren
Orten geführt. Daniel entscheidet je Befund: OSM korrigieren oder Ausnahme (Ebene 6, `netz/osm_ausnahmen.json`).

**Rangfolge bei Konflikten:** Grundsätze 0.1 → 0.8; innerhalb einer Ebene gilt die speziellere Regel nur, wo sie ausdrücklich
«Ausnahme zu …» sagt. Widersprüche, die noch nicht entschieden sind, stehen in Abschnitt 7 – bis zum Entscheid gilt der
höhere Grundsatz.

**Felder je Regel:** Nr (Ebene.Nr) · Regel · Auslöser (wann sie greift; leer = immer) · alt (frühere Nummern) · Code (Datei/cfg)
· Prüfung · heute aktiv in. «heute aktiv in» zeigt die Lücke zum Entscheid 13.11.: **alle** = in allen Wegen, die neu rechnen
(Linien-Regionen MOB/Vereina, Olten-Werkstatt, Repo-Bahnhöfe); **LR** = nur Linien-Regionen (`region_lauf.py`); **O** = nur
Olten-Werkstatt; **NE** = nur Werkstatt Neuchâtel; **Reg** / «Regionalpläne» / «alle Regionen» = nur Regionalplan; «alle
Bahnhofspläne» = nur Bahnhofpläne; **MOB/Vereina/SZU** = nur diese Linien-Region; «Kürzel (Text)» = nur teilweise; «X: fehlt» = in
X nicht; Text nach « – » ist Anmerkung. Ziel (Schritt V2): überall «alle». Nicht aus Code kommen Basel/Bern (P2b),
Thun/Ins/Murten/Kerzers (Referenzen) und die Blaupausen. **Karte «Wirkung» (seit 28.11., W0, Daniel 27.11.: «Wie soll ich wissen,
was wo wirkt?»):** `code/wirkung.py` liest diese Spalte und zeigt auf der Feedback-Seite die Tabelle Regel × Planart (gilt / teils / fehlt);
jede Regionalplan-Karte nennt in ihrer Stand-Zeile die Regeln, die dort fehlen oder nur teilweise wirken. Eine Zelle, die der
Leser nicht versteht, ist ein Lint-Fehler (R5). Die Spalte ist darum ehrlich nachzuführen, wenn eine Regel auf einen Weg kommt.

---

## 0. Grundsätze in Rangfolge

| Nr | Grundsatz | Art | alt | Prüfung |
|---|---|---|---|---|
| 0.1 | **Topologie stimmt:** jedes Gleis hängt dort an, wo es real anhängt; keine Schein- oder fehlenden Verbindungen, keine Gleissprünge, kein Gleis endet im Leeren. Farbe gehört dazu (grün = im Personenverkehr befahrbar). **An Hauptgleisen immer und ohne Ausnahme** (seit 18.11., Entscheid Daniel nach Giesshübel): jede Weiche, die von einem Hauptgleis weggeht, ist da; sie zweigt zur **richtigen Seite** ab (wie real, in Fahrrichtung; seit 9.12. nur Wunsch, siehe 2.1); die **Fahrwege** stimmen (welches Gleis über welche Weiche in welcher Richtung mit welchem verbunden ist, keine zusätzlichen, keine fehlenden). Gesperrt mit HT (siehe Kopf). | Regel | G1, T1, E1 | T1–T8, V/S, VA–VD, G7, PS «T», GS, GG, **HT** (`hauptgleis.py`, Basis `hauptgleis_basis.json`) |
| 0.2 | **Reihenfolge wie die Karte:** was klar nördlich (östlich) liegt, liegt im Plan nicht südlich (westlich); Querreihenfolge der Gleise wie real. Abstand, Winkel und Drehung sind frei. | Regel | G2, N1, L1 | L2, L3 |
| 0.3 | **Jede Weiche ab Hauptgleis sichtbar**, mindestens als Pfeil – auch in grossen Knoten, einzeln. | Regel | G3, B9, S1 | VB1, W |
| 0.4 | **Keine 90°:** Verbindungen 60° mit Ausrundung; Ausnahme Tunnelportal, Brückenflügel. | Regel | G4, R4, R5 | G2, G3, G4, GW |
| 0.5 | **Abstand:** parallele Gleise im Ebenenabstand; parallel bleibt parallel im gleichen Querabstand, in jeder Drehung, jedem Abgangswinkel und durch jeden gemeinsamen Knick. | Regel | G5, B2, 6.11., 12.11. | Q, P, QK, E, F (siehe 7.1), GQ |
| 0.6 | **Ruhe:** gerade so lange wie möglich; keine Treppen, keine unmotivierten Ecken, keine S-Kurven. | Wunsch (Ebene 5) | G6, R10, 4.11. | T7, Z, E, QK, Ebene 5, GT |
| 0.7 | **Detailgrad:** kleine Bahnhöfe ganze Anlage, grosse Knoten Hauptgleise + jede Weiche als Abgang. | Regel | G7, B16, B17 | Sicht |
| 0.8 | **Darstellung:** Symbole, Beschriftung, Kompaktheit. | Regel/Wunsch | G8 | Ebene 1.F, 5 |
| 0.9 | **Kartographische Freiheit** (seit 20.11., Daniel): alles, was die Karte lesbarer und nicht falscher macht, ist erwünscht – einfacher darf Ziel sein (kürzere Nebengleise, gleichmässigere Bahnhofsabstände, weniger Knicke), auch an abgenommenen Plänen. Grenze: 0.1 Topologie stimmt, und die **Hauptfahrwege sind intuitiv erkennbar** (durchgehende Hauptgleise gerade und dick, Abzweige als Abzweige). | Grundsatz | 20.11. | Ebene 5, Regression «Vorschlag: einfacher» |
| 0.10 | **Hinweise nach Priorität** (seit 21.11., Daniel): Hinweise mit Topologie- oder Überschneidungsfehler (Gleis über Gleis, Schnitt, falsch/nicht angebunden, fehlende Weiche/Gleis/Doppelspur, Weiche falsch herum) sind **prio** (Pin-Nummer rot), alle übrigen **nice** (orange). Claude schlägt die Einstufung vor, Daniel schaltet um (Knopf am Hinweis). Der Fahrplan nimmt prio zuerst. | Grundsatz | 21.11. | Feld `prio` in Sammlung `feedback`, seite.html |

---

## 1. Grundform – gilt für jeden Plan

### 1.A Gitter und Geometrie
| Nr | Regel | Auslöser | alt | Code | Prüfung | heute aktiv in |
|---|---|---|---|---|---|---|
| 1.1 | Gleise waagrecht auf Ebenen (24 px); Verbindungen 60°, eine Figur bleibt zwischen ihren Weichenpunkten. | | B1, W2 | spurplan_schema | PS «D» (Drehung) | alle |
| 1.2 | Ausrundung überall: Weichen, Pfeilstummel, Einmündungen, Gleisenden (7 px, DKW-Ketten 10 %). | | R5, W3, B8 | spurplan_schema `_rund_stub` | G2, G3, GW | alle |
| 1.3 | Einheitlicher Winkel: alle Diagonalen einer Anlage gleich (60°), nicht variieren, um Platz zu gewinnen. Gilt strikt im Bahnhofplan; Kippen und leichte Schrägen nur im Regionalplan (16.11., F4). Reicht der Platz für eine einzelne Verbindung nicht: volle 60°-Schräge, die auf dem anschliessenden Gleis ausläuft, kein S-Bogen – auch im Bahnhofplan (seit 17.11., S2 Konolfingen 33fs «sehr steil»); nicht an einer DKW. | | V1, 7.5 | dkw_auto, `r49_eng` | fehlt | LR (Gitter), alle (`r49_eng`) |
| 1.4 | Gleisabstand: Hauptgleise 1 Ebene; Gleise zweier Doppelspuren je 1 Ebene, zueinander 1 oder höchstens 2 Ebenen. **Eine durchgehende Doppelspur bleibt über Bahnhöfe und Strecke hinweg 1 Ebene auseinander und parallel**; mehr Abstand nur, wo ein Mittelperron zwischen den beiden Gleisen liegt (dort so viel, wie der Perron braucht, danach wieder 1 Ebene). Nebengleise, Depot, abzweigende Linien und Spurwechsel (auch ein Spurwechsel aus mehreren OSM-Stücken) schieben die Doppelspur nie auseinander – sie liegen ausserhalb oder werden Schräge (Präzisierung 25.11., Daniel: «Selnau – Saalsporthalle ist eine durchgehende Doppelspur … ohne Perron parallel»; gleiche Sache wie 0.5 und 2.15, keine neue Regel). **Seit 2.12. (R5b, Daniel zu Rothrist West «beide Köpfe ohne Handlinien»):** erreichen zwei Gleise derselben Linie den Planrand im Doppelspurabstand, liegen sie dort auf benachbarten Ebenen, auch wenn weiter innen Gleise zwischen sie treten; das Randstück reicht über die Spurwechsel der Doppelspur bis zur ersten anderen Weiche, es rückt das Gleis, auf dessen Seite die dazwischentretenden Gleise nicht herkommen (Rothrist: 400 kommt von unten, die untere 450 bleibt) | Doppelspur ohne Mittelperron | B2, A1, R1c | `buendel_kompakt`; seit 2.12. cfg `doppelspur_rand` (Standard an, R5b); seit 2.12. cfg `randstueck_lokal` (Standard an: hinter dem Mittelperron rückt das Randstück ab der äussersten Weiche wieder neben das Nachbargleis, wenn OSM dort < `kompakt_paar_m` misst; Hägendorf Gl. 4/14); seit 25.11. `spurplan_schema` cfg `linie_fortsetzung` (0.5: an einer Weiche setzt sich ein Hauptgleis in derselben Linie fort, wenn es eine gibt), `lane_guess_nah_m` 40 / `lane_guess_fern_m` 25 (Ende einer Nebengleis-Schräge knapp hinter dem Ende der Hauptgleise, wenn am Ort nur ferne Gleise liegen) – beide Standard an; `doppelspur_flach` (1.6: Stück im Bogen bleibt Gleis, wenn genau eine Partnerspur 3–6,5 m daneben gleich läuft) und `doppelspur_wechsel` (Spurwechsel aus mehreren Stücken ohne Linie, service nur siding/crossover, < 150 m, Partnerspur an den Enden auf verschiedenen Seiten = Schräge) – **Standard aus, in Linien-Regionen an** (`region_lauf`); für Olten/Aarau verschlechterten sie G0 (25.11.: Olten GS 1→16, Aarau GT 1→3) – Ausweitung offen | Q; **HD/HDz** Doppelspur-Abstand (`doppelspur.py`, Netzmodell: Paar gleicher Linie 3–6,5 m parallel ≥ 40 m, im Plan ≠ 1 Ebene ohne Perron; HDz = Gleis dazwischen), nur Messung | alle (Testfall 25.11.: Giesshübel 712 gerade, 713/717/Depot darüber; Saalsporthalle Gl. 2 eine Ebene) |
| 1.5 | **Ausnahme zu 0.5:** Nebengleise zueinander enger (55 %, bei Platzmangel bis 40 %); voller Abstand, sobald ein Hauptgleis über eine Weiche berührt – und nur dort, wo das Personen-/berührte Gleis längs tatsächlich neben dem Gleis der Nachbarebene liegt (16.11., S1b: Sasslatsch wie Sagliains). Grund: Pfeile in Anlagen werden später durch die richtigen Anlagen ersetzt (bestätigt 13.11.). Lange parallele Nebengleise wie Sagliains (Autoverladgleis) sind selten, dort eher OSM-Unschärfe. | Nebengleis neben Nebengleis | B2, A2, 7.1 | spurplan_schema `build_ly`, `ebene_eng_laengs` | Q – **anpassen**: gegen die erlaubte Ebene prüfen | alle |
| 1.6 | Stoss oder Gleisende > 1 px neben dem Nachbargleis ist ein Fehler; kein Knubbel (gerades Stück über den Anfang einer Ausrundung hinaus), auch an Pfeil-Stummeln (16.11., S1b Sagliains). **Seit 17.12. (T0, GGk):** ein Gleisende, das in ein anderes Gleis mündet, endet im Strich dieses Gleises – sticht seine runde Kappe daneben heraus, wird das letzte Stück (gerade oder Ausrundung) um das kleinste Mass gekürzt (≤ 2,5 Strichbreiten), bei dem die Kappe im Nachbarstrich liegt; Topologie gleich. Nur wo das Ende schon auf dem Gleis liegt (≤ 1 px) und an einer OSM-Weiche (≤ 8 px) – ein Ende weiter daneben oder ohne Weiche ist ein Topologiefehler und bleibt Befund (Kürzen hätte ihn versteckt: Aarau e066 wurde zur Einmündung ohne OSM-Verbindung HT2, Solothurn HT5 14→26). Ein Codeweg als Abschluss jedes Plans der Seite (Bahnhofplan, Regionalplan, Stummel). **Dickenwechsel ist zulässig (Daniel 17.12.: «als zulässigen Fehler ignorieren … wenn es doch stört, seh ich es optisch gut»):** endet ein dickes Gleis an einem dünneren (Strecke → Nebengleis, Dreischienengleis Zweisimmen, Chamby vor dem Pfeil Blonay), zählt GGk nicht. Offen: Ausrundungen, die sich vom Gleis wegbiegen. | | E7, A3, W9 | spurplan_schema `_knubbel`, G6; `kappen.py` (in `feedback/bauen.py`, alle Pläne) | G6, G7, GGk (`id_topologie`) | alle (`kappen.py`: Seite; nicht Basel/Bern, deren SVG nicht lesbar ist) |
| 1.7 | Kein Gleis deckt ein anderes (> 12 px deckungsgleich); kein Perron auf einem Gleis. | | E4, A5 | | VD1, VD2, G8 | alle |
| 1.8 | Kein Gleis wechselt die Ebene ohne Weiche oder Werfung; keine Badewanne (Mulde ohne Weiche bleibt oben, wenn frei). **Ausnahme:** Randzone (1.10) darf vor dem Planrand ohne Weiche die Ebene wechseln; derselbe Abstand gilt dann im Regionalplan und im Nachbarbahnhof weiter (16.11., F2). **Seit 24.11. (K0d, Selnau HB-Ende):** eine OSM-Weiche zählt nur, wenn ihr Abzweig gezeichnet wird (stillgelegter Abzweig zählt nicht); ein Gleis, das so ohne gezeichnete Weiche über einen Bogen in ein Stumpfgleis (Prellbock/Gleisende im Plan) weiterläuft, behält seine Ebene bis zum Ende. | 24.11. | F11, F10, 7.3 | `f10`, spurplan_schema `stumpf_fortsetzung` | E, PS «E», HT2 | alle |
| 1.9 | Zwischengeraden zwischen zwei Spurwechseln entfallen (Gleise rücken zusammen), ausser dazwischen liegt ein Gleis mit Perron oder Nummer. **Im Bahnhofplan (seit 19.11., K0):** wechselt ein Gleis zweimal in dieselbe Richtung die Ebene und liegt dazwischen ein waagrechtes Stück unter 2 Ebenen ohne Weiche, Gleisende oder Nummer, werden die beiden Schrägen zu **einer** 60°-Schräge in der Mitte zusammengelegt (Aarau, Zweisimmen). **Seit 20.11. (K0b):** auch über einen Wechsel dünn↔dick hinweg (Klassengrenze kommt in die Mitte der neuen Schräge, Zweisimmen), auch mit steilem S-Bogen als Schräge, und mit Weiche am Knick, wenn der Abzweig auf eine Ebene zwischen den beiden Enden führt: dann zweigt er **direkt aus der Schräge** ab (Solothurn, Hinweis xke0). Längeres Stück (Selnau, ZL) nur auf Daniels Entscheid – Zählung ZG/ZL. **Seit 2.12. (R5b, Rothrist West):** kommt an einer Weiche ein Spurwechsel von der Gegenseite an und wechselt das Gleis dort gleich weiter in dieselbe Richtung die Ebene, ist das **eine** Gerade durch die Weiche; das dritte Gleis mündet ausgerundet in die Schräge (vorher Knick/Knubbel an der Weiche; wirkt auch in Olten an einer Stelle); seit 3.12.: die Gerade bekommt dort auch mit `r48` keine Anfangsausrundung – sonst biegt sie ins dritte Gleis und die Verbindung zum anderen Ast fehlt (Rothrist 450 Olten ↔ 450 Bern unten). | 19.11. / 20.11. / 2.12. | B7, F7 | spurplan_schema `zg_zusammen`, `zg_max_ebenen`, `zg_klassen`, `zg_cbogen`, `zg_abzweig`; seit 2.12. `schraeg_durch_weiche` (Standard an) | Z, F7, `zwischengeraden.py` (ZG) | alle |
| 1.26 | Nebengleise liegen so nah am Stammgleis wie möglich: eine Nebengleis-Kette unter dem Stammgleis rückt hoch bis direkt unter die nächste Kette, die sie längs überlappt (höchstens bis unter das Stammgleis) – nur wenn sie über Weichen ausschliesslich nach oben anschliesst und keine ihrer Schrägen dann über einem Gleis dazwischen läuft (Solothurn); Querreihenfolge bleibt (17.11., G1 Glion: Gleis ohne Perron lag sieben Ebenen tiefer, weil das Depot dahinter dieselben Ebenen brauchte). Perrongleise bleiben, wo die Schichtung sie hinlegt. | Nebengleis unter dem Stammgleis | – | spurplan_schema `ebenen_zum_stamm` | W56/Sicht | alle |

### 1.B Planrand und Abgänge
| Nr | Regel | Auslöser | alt | Code | Prüfung | heute aktiv in |
|---|---|---|---|---|---|---|
| 1.10 | Streckengleise verlassen den Plan im Standardabstand: gleiche Linie oder Gleis ohne Liniennummer 1 Ebene, verschiedene Linien 2 Ebenen. Gilt nur für **Streckengleise**; Nebengleis-Bündel behalten ihren Abstand (1.5) bis an den Rand. Der Abstand am Rand wird im Regionalplan und im Nachbarbahnhof gleich übernommen (16.11., F1/F2). | Streckengleis am Rand | E5, A4, Randzone, 7.2 | `randzone`, a4_rand | planrand_pruefung | **LR** (Randzone), alle (a4) – Widerspruch 7.2/7.3 |
| 1.11 | Streckengleis nach der letzten Weiche läuft auf seiner Ebene gerade aus dem Plan; nicht im parallelen Bündel, wenn ein Nachbar schräg bleibt. | | R33b, F4 | spurplan_schema | E | alle |
| 1.12 | Abgang mit Liniennummer und Richtungsort (näherer Ort; hat ein anderer Abgang schon den Ort, der andere Ort der Linie). | | B10, Z2 | exit_town, linienenden.json | T | alle |
| 1.13 | Abgang mit Pfeil nur, wenn das Gleis ≥ 300 m weitergeht oder zu Bahnhof/Anschluss führt; echtes Gleisende → Stumpen mit Prellbock – auch nahe am Rand des Regionsausschnitts (seit 18.11., T-SZU Uetliberg: «Linie 713 ↑»). | | T12, «echte Gleisenden» | `gleisenden` (auch straenge `_am_rand`) | T5, S2 | LR (Gleisenden), alle (T12) |
| 1.14 | Pfeile zeigen nur nach aussen, nie auf ein Nachbargleis (< 1,5 Ebenen); sonst kurzer Stumpen richtig gezeichnet, nie ersatzlos löschen. Pfeilspitze ≥ ½ Ebene neben jedem Gleis. | | 4.11., A6 | `pfeil_aussen` | GP | **LR** |
| 1.15 | Schräg den Plan verlassende Gleise, die nebeneinander knicken, behalten quer den Abstand von davor (Knickversatz d·tan(θ/2)). | Bündel knickt | 12.11. (S1) | `stub_buendel_davor` (nur Stummel am Rand) | QK, GQ | alle (nur Stummel) |
| 1.16 | Weichen bis 150 m hinter einem seitlichen Abgang als kurzer Stummel auf der Abgangsschräge. | | T15, R39b | spurplan_schema | – | alle |
| 1.28 | Nebengleis läuft an einem inneren Knoten längs aus dem Plan, an dem weitere Nebengleise enden (z. B. direkt hinter einer DKW): nur das Gleis in seiner Flucht läuft weiter (kurzes Stück in der Flucht, Pfeil nach aussen); die anderen enden dort nicht, der Knoten bleibt an Ort und behält seine Ebene; ein Abgang wandert nie über eine DKW zurück (seit 17.11., S2 Konolfingen 8bce «Pfeile retour»). | Gleis verlässt den Plan an einer Verzweigung | – | `rand_flucht` | VA1, Sicht | alle |
| 1.27 | Bahnhofsachse läuft durch: liegt ein Bahnhof < 3 km vor dem Ende seiner Linie und setzt dort eine andere Linie ohne Richtungsumkehr fort (≤ 75°), läuft die Achse auf ihr weiter; mit Umkehr (Spitzkehre, z. B. Zweisimmen 120/321) endet sie (17.11., G1 Glion: 121/122, «keine Spitzkehre»). | Linienwechsel im Bahnhof | – | topologie_linien `achse_durchgehend` | Sicht | LR |
| 1.30 | **Kein loses Gleisende:** jedes gezeichnete Gleisende ist ein Prellbock, ein Pfeil (Abgang mit Beschriftung) oder mündet in ein Gleis. Stoss bis 2 px gilt als verbunden; Brückenflügel und Unterbrüche an einer Niveautrennung (gegenüber setzt das Gleis fort) sind keine Enden. (Entscheid Daniel 24.11. abends, Testfall Giesshübel 717: drei lose Enden) | | – | – | **GE** (`grundpruefung.py`, Basis `grundpruefung_basis.json`) | alle (Prüfung) |

### 1.C Perrons und Nummern
| Nr | Regel | Auslöser | alt | Code | Prüfung | heute aktiv in |
|---|---|---|---|---|---|---|
| 1.17 | Jeder Perron aus OSM/SBB wird gezeichnet (≥ 3 m), mindestens 40 px, nie über Gleise oder Weichenbögen; Lage dort, wo seine Gleise liegen; an mehreren Gleispaaren je Paar ein Balken; beidseitige Perrons bleiben. | | B13, P1, 4./5./6.11. | `perron_frei`, `perron_abschnitt`, `perron_teile`, `perron_beidseitig` | P1, PF | **LR** (ausser beidseitig) |
| 1.18 | Perronlänge **80 px** für alle Pläne, Gleisnummer in der Perronmitte (13.11.: 110 px aufgehoben). | | B14, Z1, 5.11., 7.6 | `perron_standard_px` | fehlt | LR 80 / sonst noch 110 (V2) |
| 1.19 | Perronformen: Querperron an Kopfgleisen als U oder L um die Gleisenden. | Kopfgleise mit Querperron | 8.11. | – (P2a) | PF | fehlt |
| 1.20 | Gleisnummern: SBB-Perronkanten > SBB-Perronflächen > OSM; nur Gleise mit Perron; Halt mit einem Gleis ohne Nummer; fehlt sie überall «?». `ref` in Gleisnummernform ist ein Gleis, keine Linie. | | R6, E10, D11, 6.11. | gleisnummern_sbb, `gleisnummer_aus_ref` | G1 | alle (MOB: aus_ref aus) |
| 1.29 | Ein Gleis mit zwei Nummern (eine Kette, z. B. Selnau Gl. 1 → HB SZU Gl. 21): jede Nummer, neben deren Teil ein eigener Perron liegt, wird angeschrieben (Perron zur Hälfte neben diesem Teil und mehr als neben dem Teil der Hauptnummer); Teile ohne eigenen Perron bleiben ohne Nummer (Dulliken 12/13). | Kette mit mehreren Gleisnummern | K0e 24.11. | `nummer_je_perron` | Sicht | alle |

### 1.D Farbe und Inhalt
| Nr | Regel | Auslöser | alt | Code | Prüfung | heute aktiv in |
|---|---|---|---|---|---|---|
| 1.21 | Grün = im Personenverkehr befahrbar (aus den Fahrwegen): Gleise ohne service, Perrongleise, Durchfahrgleise beidseitig am Streckengleis (auch siding, nicht yard); sonst schwarz; schwarz unter grün. Ein Gleis nur für Güterverkehr (`railway:traffic_mode=freight`) ist schwarz, auch ohne service und mit Liniennummer; sein Abgang mit schwarzem Pfeil und schwarzer Beschriftung «Linie / Ziel»; nur die Farbe – Lage und Abgänge wie beim Streckengleis (sonst verlor Solothurn 415 seinen Streckenabgang) (seit 18.11., Entscheid Daniel, T-SZU 717 Giesshübel – Wiedikon; umgesetzt 24.11., T-SZU1). | | B3, E1, D3, R1 | verbindungen_pruefen; Güterverkehr spurplan_schema `gueter_schwarz` | E1-Prüfung | alle |
| 1.22 | Meterspur/Schmalspur braun (dick Strecke/Perrongleis, dünn Nebengleis), auch Perrons, Prellböcke, Pfeile, Nummern; Dreischienengleis grün mit braun gestrichelt. | | Z4, 4./6.11. | spurplan_schema | Sicht | alle |
| 1.23 | Stillgelegtes (disused) nicht zeichnen; Bushalte sind keine Perrons. **Seit 24.11. (K0d, Daniel: «das Tramperron von zwei Ebenen weiter oben»):** ein Perron, neben dem (bis 15 m) nur Gleise liegen, die mindestens zwei Ebenen (OSM `layer`) höher oder tiefer sind, gehört nicht zu ihnen (Tramhaltekanten über dem SZU-Tunnel in Selnau und am HB). Fehlt ein Perron in OSM, ergänzt ihn das Override `platforms_plus` als Ortswissen (Abschnitt 6; HB SZU zwischen Gl. 21/22). | 24.11. | R7, D6, 5.11. | spurplan_schema `perron_ebene`, Override `platforms_plus` | fehlt | alle |
| 1.24 | Hauptgleis aus Funktion: Perrongleis, Fortsetzung eines endenden Streckengleises bis zum Perrongleis, oder Kette usage=main/branch zwischen zwei Streckengleisen ist Hauptgleis; an der Weiche läuft das Hauptgleis weiter (Perrongleis vor Nebengleis). | | 3.11., `haupt_fortsetzung` | `hauptgleis_funktion`, `haupt_fortsetzung` 0.15 | fehlt | **LR** |
| 1.25 | Gleis bleibt Gleis: gerades Gleis mit Ebenenwechsel an den Enden behält ≥ 40 px bzw. 35 % seiner Länge. | | 3.11. | `gleis_mindestlaenge` | fehlt | **LR** |

---

## 2. Muster – greifen, wo der Code sie im Ort findet

Jedes Muster hat einen Prüfstand-Baustein (`pruefstand_bausteine.py`) und ein Soll-Bild; auf der Seite soll je Plan stehen,
welche Muster erkannt wurden (V0).

| Nr | Muster | Regel | alt | Code | Baustein / Prüfung | heute aktiv in |
|---|---|---|---|---|---|---|
| 2.1 | Weiche | zweigt ab wie real (Seite, Richtung, stumpf/spitz); Reihenfolge entlang des Gleises wie real. **Seit 9.12. (Daniel, P1: «Weichenseite ist egal, besser es gibt schöne Pläne»):** die Seite (oben/unten) ist auch an Hauptgleisen nur ein Wunsch – Ruhe geht vor; Weiche, Reihenfolge längs und Fahrwege bleiben hart; HT4 bleibt Bericht. **Seit 1.12. (HT9, Daniel 4xdm Aarburg P21):** auf der freien Strecke gehört ein Anschluss zur Strecke, an der seine Weiche liegt (nicht an den Rand der Nachbarstrecke geschoben); liegt die Weiche mitten im Nebengleis, beginnt der Stumpen an der Weiche; Anschluss- und Spurwechselweichen liegen auf derselben Seite jedes Spurwechsels wie in OSM; ein zweiter Spurwechsel wird nicht über einen schon gesetzten gelegt, sondern auf seine OSM-Seite verschoben (Gorgier–Concise); keine Anschlussweiche in der Ausrundung einer Weiche oder an einem Abzweig-Knoten. **An Abzweig-Knoten der freien Strecke** (1.12., Aarburg Süd): das gerade durchgehende Gleis wird zuerst verbunden, der schräge Abzweig beginnt mit Ausrundung auf ihm (`_durchgehend`, `_abzweig_ausrunden`, `_stoesse` nach bester Fortsetzung) | R2, R3, V6, T2, T3 | spurplan_check «F», `r38_seite`; `netz_lage._nebengleise` (1.12.) | VC1; Regionalplan HT9 (`topologie_register.py`, Reihenfolge längs der Strecke) | alle – Prüfung HT9 nur auf der freien Strecke der Regionalpläne |
| 2.2 | Spurwechsel | eine 60°-Diagonale; **zwei Spurwechsel hintereinander (Typvorlage «anzahl 2», seit 22.11.):** Reihenfolge wie OSM (`richtung`), dazwischen ein kurzes gerades Stück (`SW_GAP` 28 px) – vorher begann die zweite Weiche vor dem Ende der ersten (Bevaix, Bern Brünnen, Riedbach, Tüscherz, St-Blaise CFF); auf freier Strecke nur im geraden parallelen Stück, einzeln, nicht ineinander; Nebengleise zweigen nie im Spurwechsel ab; crossover zwischen zwei Streckengleisen ist immer Schräge; **seit 20.11.:** ein Gleiswechsel, den OSM in mehrere Stücke ohne Weiche dazwischen teilt, ist als Ganzes Schräge (kein eigenes Mittelgleis, die Streckengleise bleiben parallel – Selnau j9ou; an seit 24.11., Schritt K0c; nur zwischen Streckengleisen mit Personenverkehr) | R11, R12, N7, F6, T7, Randzone | `verbindung_schraeg`, `r34_kette`, `r34k_max_m` | G5, r5_halt | alle |
| 2.3 | Weichenstrasse | Diagonale läuft zum entferntesten Gleis durch, die näheren zweigen ab. Mündet ein schräger Anschluss von der anderen Seite in einen Zwischenknoten einer geraden 60°-Kette, läuft er als deren Verlängerung ein; Gleise vom selben Fuss auf nähere Ebenen zweigen aus ihm ab (seit 18.11., S2 Konolfingen yz3m «Gleis von 6 und von 5 kreuzen») | B6, F5 | spurplan_schema, `r45_anschluss_gerade` | osm_abgleich 3. Zuordnung (Abzweig bis 60 px schräg neben der Weiche) | alle |
| 2.4 | DKW / EKW / Schere | OSM-Elemente < 20 m, die ein Gleis kreuzen = DKW mit Symbol an Ort, liegend, Klammern in den stumpfen Winkeln; Kette durch DKW eine gerade 60°-Linie; Durchschneidung mittig zwischen zwei Diagonalen. Endet die Kette an einer DKW und läuft dahinter ein Streckenabgang weiter, liegt die DKW auf der Geraden und der Abgang setzt sie fort (seit 17.11., S2 Konolfingen 430 nach Hasle). Eine OSM-DKW/EKW mit weniger als 4 Armen in OSM ist eine einfache Weiche (Tag unvollständig; Entscheid Daniel 17.11., Konolfingen 1689231106). Umgekehrt: eine OSM-Weiche mit 4 Armen in einem Knoten, je zwei auf jeder Seite (X-Form, Arme einer Seite ≤ 20° auseinander), ist eine DKW mit Symbol, auch ohne `railway:switch` (seit 18.11., Entscheid Daniel, T-SZU Depot Giesshübel 1263316996/1263338286; Dreiwegweiche = 3 Arme auf einer Seite, bleibt Weiche; enden alle vier Arme am Knoten, werden je zwei gegenüberliegende zu einer durchgehenden Linie zusammengesetzt; liegt im Plan eine Seite ganz auf der Ebene des Knotens, zeigt das Symbol die Gegenseite – umgesetzt 24.11., T-SZU1) | E3, B8, V2–V4, T5, W4 | `dkw_auto`, `r45_ende_abgang`, DKW_3ARME / osm_abgleich `dkw_osm_unvollstaendig`; 4-Arm-Knoten spurplan_schema `dkw_4arme` (`dkw_4arme_finden`, auch in osm_abgleich; `dkw_4arme_linien` = Ways zu Linien zusammensetzen, aus: verschob Aarau) | VA1, VA2, Montreux-Westende | **LR** (dkw_auto), alle (Rest) |
| 2.5 | Kreuzung ohne Verbindung | Lücke im unteren Gleis nur bei Niveautrennung (bridge/tunnel/layer), Brücke mit Flügeln, Tunnel Lücke mit grauen Portalen an beiden Enden (seit 3.12., Daniel: «keine Brücke über Tunnel, aber dann hat das Portal gefehlt»; alt: Tunnel nur Lücke; mehrere Kreuzungen am selben unteren Gleis bis 40 px = ein Tunnel; Bahnhofplan T4 und Regionalplan gleich, Code `t4_portal`); gleiche Ebene beide durchgezogen; Werfung = Ebenenwechsel unter/über der Kreuzung (bestätigt 13.11.). **Seit 2.12. (R5 Rothrist–Born):** die Höhe gilt fürs zusammenhängend gezeichnete Gleis – ist ein Tunnel-/Brückenstück im Plan gestaucht, zählt ein Nachbarstück bis 40 px, aber nur, wenn sich die beiden Ways in OSM wirklich kreuzen; «Ende» heisst Ende des gezeichneten Gleises, nicht Way-Grenze; die Zuleitung eines seitlichen Abgangs (Weiche → Abgangspunkt) gehört zum Abgang. Im Regionalplan bekommt eine Strecke oder ein freier Pfeil, die an einem seitlichen Abgang beginnen und ein Gleis desselben Bahnhofs kreuzen, dieselbe Lücke (Tunnel nur Lücke). **Seit 2.12. (R5b, Daniel: «Lücke genau dort, wo OSM-layer sich unterscheiden»):** ein seitlicher Abgang kreuzt ein Gleis im Plan auf dem gezeichneten Stück genau des Ways, den er in OSM kreuzt – er läuft dazu auf seiner Ebene weiter und steigt später (nie früher); das Netzmodell legt den Abgangsknoten an den gezeichneten Steigpunkt (seit 3.12., sonst misst HT5 den Fahrweg auf einer nicht gezeichneten Geraden); der Warp gibt dem gekreuzten Stück Platz für alle Schrägen. Beide Köpfe Rothrist mit demselben Symbol: Lücke im unteren Gleis, Portale am unteren, weil beide in OSM Tunnel sind (West 400 unter 450, Ost 453 unter beiden 450ern); im Regionalplan dasselbe Symbol wie im Bahnhofplan (Rothrist: beide Köpfe Tunnel → Portale) | B19, T4, 6.11.; 2.12. R5, R5b | `kreuzung_schnitt`, spurplan_schema `_t4_auto` (`_niveaus`, `_kette`), netz_lage `_kreuzungen`, `_abgang_kreuzungen`/`_ak_linie` (Lage `abgang_kreuzungen`, Standard an; seit 2.12. Strecke darf bis `abgang_kreuzung_tol_px` 8 px versetzt am Abgang beginnen, Lage `strecke_ohne_bahnhofways` (Standard aus, Probe R5b): Ways, die ein Bahnhofplan zeichnet, aus der ID der Strecke nehmen); seit 2.12. spurplan_schema `abgang_kreuzort` (Standard an), `abgang_kreuz_rand_px` | X, unterwerfung (Schritt K), GS; **OK1/OK2** `osm_kreuzungen.py` (seit 2.12.: jede OSM-Kreuzung zweier gezeichneter Gleise muss im Plan als Kreuzung stehen, mit Lücke bei Niveautrennung); **Test** `luecke_wie_osm` (seit 2.12., `spurplan/tests_plaene.json`, Rothrist-Bahnhofplan: jede gezeichnete Kreuzung mit verschiedener OSM-Ebene hat eine Lücke, gleiche Ebene keine, jede Lücke liegt an einer solchen Kreuzung; nicht bestanden = nicht veröffentlichbar, Kopf «AS») | LR (Bahnhof), Reg |
| 2.6 | Abzweig / seitlicher Abgang | ausgerundet unter 60°; ein Abzweig läuft höchstens eine Achse parallel und geht dann weg; parallele Abgänge bleiben parallel | B11, W5 | spurplan_schema | ab30, ab60 (Schritt A2) | alle |
| 2.7 | Bündel knickt | parallele Gleise knicken gemeinsam, Querabstand danach = davor (Ausfahrten, Spurwechselpaare, Abgänge, Stummel, **Regionalstrecken**). Regionalstrecke (seit 26.11., F4a, qzk1 Giesshübel–Selnau, Saalsporthalle): knickt die Strecke am Anschluss oder flach (über 8° = `schraeg_max`, darunter gilt die schräge Gerade 4.5), bekommt jedes Gleis seinen eigenen Eckpunkt im gleichen Abstand (Gehrung), nie alle Gleise auf derselben Querlinie | 12.11., IDEEN «Bündel als Einheit»; 26.11. Regionalstrecke | Stummel: `stub_buendel_davor`; Regionalstrecke: netz_lage `port_knick_parallel` (route_geom Eckpunkt vor dem Anschluss, track_line Gehrung auch ≤ 25°); **seit 2.12. (R5):** Gleis aus einem seitlichen Abgang läuft in Stummelrichtung gerade bis zum ersten echten Knick (kein 2–3-px-Versatz am Stummelende), netz_lage Lage `abgang_gerade` (Standard an); **seit 2.12. (R5b):** seitliche Abgänge derselben Strecke zur selben Seite steigen im Bahnhofplan parallel im Querabstand ihrer Ebenen (Rothrist Ost 450: 24 statt 35 px), spurplan_schema `abgang_kreuzort` | buendel_knick, QK, GQ (nur am Knick – Messung über die ganze Länge fehlt, F4) | Stummel + Regionalstrecke; Bahnhofplan-Bündel offen (F4) |
| 2.8 | Gleisdreieck | kein fester Standard: Darstellung mit der meisten Ruhe nahe der Geografie (eine Achse, Zulaufstrecke teilt sich auf zwei Schenkel ≤ 90°, ausgerundet) | 3.11. | knoten.json | Sicht | alle |
| 2.9 | Kreuzungsbahnhof zweier Linien | im Regionalplan X: je Linie eine gerade Achse, Kreuzung unter 60° in der Mitte | N2, W7 | Override «seitlich» | W1 | O (Kerzers) |
| 2.10 | Anschluss-/Abstellgleise | jede Weiche nach OSM, zusammengedrängt, ohne Längenmassstab. **Seit 21.11. (Daniel, Avenches):** ein Stumpfgleis, dessen gerades Ende ein anderes Gleis ohne Weiche schneidet, endet kurz vor dem Schnitt (in OSM liegt das Ende davor, erst die Stauchung schiebt es darüber) | E6, D2, (B16 widerspricht – entschieden: E6) | `spurplan_schema` `_stumpf_vor_schnitt`, cfg `stumpf_vor_schnitt` (`stumpf_schnitt_px` 8, `stumpf_min_px` 6) | GS (G0) | alle |
| 2.11 | Kopfgleise / Stumpfgleise | endet daneben (< 30 m) ein weiteres Gleis: Kopfbahnhof, keine fehlende Weiche; nie bei Gleis mit Nummer oder auf anderer Ebene. **Seit 15.12. (TG1):** R27b schliesst nur noch Lücken aus `netz/osm_luecken.json` (REGELN 6) | R27b | spurplan_schema | – | alle |
| 2.12 | Meterspur neben Normalspur | Meterspur wird gezeichnet wie Normalspur (eigene Pläne, Regionen); bis ~40 m neben Normalspur in deren Plan mitgenommen. «Im Regionalplan nur als Stummel mit Ziel» aufgehoben 13.11. Am gemeinsamen Knoten (Rollbock Ins) setzt die Meterspur genau am Ende des gezeichneten Normalspurgleises an (0.1; seit 19.11., K0, Hinweis Ins 1470). | E8, D9 | `meterspur_cfg.d_max`, `ms_anschluss_fang` | – | alle |
| 2.13 | Schiebebühne | Depotgleise mit gemeinsamem Anfang ≥ 40 px, Bühne gestrichelt | 4.11. | `schiebebuehne` | – | **LR** |
| 2.14 | Tunnelportal | Klammer nur, wo alle Gleise gerade und parallel (±18 px); ausnahmsweise 90° | 4.11., R4 | netz_lage | – | alle |
| 2.15 | Strecke ist Fixpunkt; abgehende Linie = seitlicher Abgang | **Die Strecke ist der Fixpunkt** (Entscheid Daniel 24.11. abends, Selnau/Giesshübel): die Achse folgt der Strecke, auch wo sie im Planfenster knickt – Neben-, Abstell- und Depotgleise orientieren sich an ihr, nie umgekehrt (kein Ab- und Wiederaufstieg eines Streckengleises wegen Nebengleisen). **Eine Linie (Streckengleis ohne service), die im Planfenster um mehr als 30° von der Achse weggeht** (Sehne über 150/225/300 m ab ihrer Weiche gegen die Achstangente an der Weiche; an der Weiche läuft die Strecke nach beiden Seiten ±15° zur Achse weiter, und der Ast ist eine andere Linie – sonst ist es die Strecke selbst im Bogen, z. B. MOB Jaman/Gstaad), **wird an ihrer Weiche zum seitlichen Abgang nach 2.6** (ausgerundet, 60°, Pfeil mit Liniennummer und Ziel, Seite und Richtung aus der Geografie): sie bekommt **keine Ebene nach ihrem seitlichen Abstand**, und **hinter dem Pfeil wird nichts gezeichnet** (Ausnahme zu 1.16: keine angedeuteten Weichen; Gleise, die nur über diese Linie erreichbar sind, z. B. Anschlussgleise an ihr). Läuft der Ast im Fenster-Umkreis wieder auf die Streckengleise des Bahnhofs zurück, greift die Regel nicht. Gilt für alle Pläne (Testfall Giesshübel 717: vorher Ebene weit oben, Querstück und Stummel hinter dem Pfeil, drei lose Enden). Knickt die Strecke zwischen zwei Betriebspunkten (> 30°, kürzer als ein ruhiges Stück), entsteht kein gemeinsamer Knotenplan; der Ast wird am Betriebspunkt gezeichnet, an dem andere Gleise über den Knick hinaus geradeaus weiterlaufen (≥ 200 m im Umkreis 350 m): seine Gleise verlassen den Plan als seitlicher Abzweig zur Knickseite (2.6) (Ergänzung 24.11. Teil 2: Giesshübel 712 nach Saalsporthalle). Abgrenzung: 1.27 bleibt. Verworfen 24.11. abends: Achse dem längsten Bündel folgen lassen (cfg «achse_knick», gestrichen – die Strecke ist Fixpunkt) | 18.11. (Neufassung 24.11. abends) | `spurplan_schema` cfg `linie_abgang` (Standard an; `linie_abgang_grad` 30, `linie_abgang_m` 150; Stummelknoten an der Weiche, `_LINIE_WEG` = Knoten hinter dem Abgang), `straenge` Konfig `knoten_knick` (Standard an, `knick_abgaenge.json`), `region_lauf` → cfg `knick_abgang`, `spurplan_schema` `_KNICK_DY` | GE (loses Ende hinter dem Pfeil), GS, GG, GW; Baustein «knick_abgang» fehlt | alle (Linie > 30°: Giesshübel 717); Knick zwischen Betriebspunkten: SZU (Giesshübel/Saalsporthalle) |

---

## 3. Knoten-Zusatz – nur was von der Grösse abhängt

| Nr | Regel | Auslöser | alt | Code | Prüfung | heute aktiv in |
|---|---|---|---|---|---|---|
| 3.1 | Grosser Knoten: nur Hauptgleise + jede Weiche in die Anlage einzeln als Abgang | grosse Nebengleisanlage (Olten, Bern, Basel, Däniken RB, RB Limmattal, Buchs SG, Weyermannshaus; nicht Olten Hammer) – **Schwelle aus OSM fehlt** | B17, D1 | `--hauptgleise` (von Hand) | Sicht | O, Basel/Bern fest |
| 3.2 | Planfenster: jede Weiche, an der ein Strang des Betriebspunkts beginnt, liegt im Plan; Fenster bis zum Abzweig, wenn Gleise sich ≤ 1 km hinter dem Rand trennen; endet, wo das Fenster des Nachbarn beginnt. **Seit 29.11. (T0):** jede Weiche hat genau einen Ort (Kopf «HT8»). **Seit 30.11. (T0b):** liegt eine Weiche in zwei Bahnhofplänen, gehört sie dem Plan mit Hand-Linien (`zeichnen.linien`, px), sonst dem mit dem näheren Bahnhof (wie 3.6); der andere Plan wird neu gebaut, sein Fenster endet vor der Weiche, seine Typvorlage lässt den Spurwechsel an diesem Ende weg (Boudry gibt 37226946 an Colombier ab). Schneidet der Planrand einen Spurwechsel, gehört er ganz dem Plan, der ihn bis an den Rand zeichnet – die Strecke zeichnet ihn nicht nochmals (Olten/Hauenstein 137711933, Schönenwerd 369861204: angesehen, je einmal gezeichnet; auf der Strecke ergänzt wäre er doppelt). T13 (Fenster endet am Nachbarfenster) wirkt weiter nur im Workflow `plaene` (`lauf.py`) **Seit 15.12. (TG1, Daniel 15.12. «Fenster aus Topologie»):** das Fenster kommt aus dem Gleisgraph wie im Pilot SAT – eine zusammenhängende Anlage wird ganz gezeichnet bis zu einer ruhigen Stelle, statt nach Querabstand (`d_lim`) mitten in der Anlage abgeschnitten zu werden; Pläne dürfen dafür grösser werden (Anlass: lose Enden Giesshübel-Depot, Solothurn; ein Abgang mitten in der Anlage zeigt sonst ins Nachbargleis, Versuch 554faa5 zurückgenommen). Umsetzung: Schritt TG1 – Versuch 15.12. zusammen mit dem Gleisende-Typ aus dem Graph (Branch `tg1-teil2`) zurückgestellt, weil das abgenommene Rothrist ein loses Ende bekam (Weg A, Daniel 15.12. 14:38); fehlt. | | T11, T13, 3.11., 29.11., 30.11. | straenge `anker_m`, `fenster_streckenende`; Weichen-Besitz `region_olten_lauf.py` + `SPUR_FREMDE_WEICHEN` (`spurplan_schema.py`, `vorlage.py`), `topologie_orte.py` | V1–V3, S1–S3, HT8 | LR (vollständig), sonst `s_min_fix`/`s_max_fix` von Hand; O (Weichen-Besitz 30.11.), NE (Weichen-Besitz 30.11.), LR: fehlt – Weichen-Besitz |
| 3.3 | Knotenpläne: Pläne nur an ruhigen Stellen schneiden (≥ 500 m ohne Weiche); nahe Betriebspunkte teilen einen Plan (≤ 2500 m); Halte ohne Weiche schneiden nie | | 3.11., T9 | straenge `--knoten` | – | **LR** |
| 3.4 | Jeder SBB-Betriebspunkt ist in einem Plan enthalten (eigener oder gemeinsamer Knotenplan, 13.11.: «eigener Plan je Betriebspunkt» aufgehoben); ein Abzweig mit Weichen ist nie nur ein Knick | | R8, R14, T8 | | O2 | alle |
| 3.5 | Kreuzungsgleis (beide Enden auf demselben Streckengleis, ≤ 600 m) gehört samt Weichen zum näheren Betriebspunkt. Kreuzungsstelle aus zwei Streckengleisen (zwei getrennte Wege zwischen denselben zwei Verzweigungen, je ≤ 600 m) gehört samt beiden Weichen zum Betriebspunkt, der ihrer Mitte am nächsten liegt (seit 18.11., T-SZU Borrweg: Weichen gingen an Binz und Friesenberg). **Seit 16.12. (TG1 Chat 7, Daniel 21:46/21:51):** ein Ausweichgleis auf freier Strecke (Nebengleis zwischen zwei Weichen desselben Streckengleises, dazwischen keine weitere Weiche, ≥ 300 m von jeder anderen Weiche des Betriebspunkts) gehört zur Strecke, nicht zum Bahnhof (Zweisimmen–Oeschseite, Kehre); ein Streckengleis, das an der Weiche einer fremden Linie endet (in den vollständigen Daten läuft dort eine Strecke mit Liniennummer ausserhalb der Region weiter), ist weder Betriebspunkt noch Strang – die Linie zeichnet der Bahnhofplan als seitlichen Abgang (2.15); Nebengleise, die nur dort hängen, fallen weg (Giesshübel 717 → Wiedikon, 720 nicht aufgenommen). Die Kantengeometrie einer Strecke kommt aus dem Strang mit den kürzesten Endstücken zu den Betriebspunkten | TG1 Chat 7 (16.12., HT8b Zweisimmen/Selnau) | 5.11. | `kreuzungsgleis_m`, `ausweich_frei_m` (300); region_vorbereiten/straenge «Kreuzungsstelle», `fremd_enden.json` | V1/V2, S1, GG, HT8b | **LR** |
| 3.6 | Anschluss- und Industrieanlagen bis etwa 4–5 Gleise (Mass Cornaux), die an der Strecke eines Bahnhofs hängen, kommen ganz in dessen Bahnhofplan (auch ~700 m vom Bahnhof weg, Avenches), besonders wenn sie einfach sind; grössere Anlagen nach 3.1. Ein Neben-/Anschlussgleis gehört zum Betriebspunkt, dem seine Weiche am nächsten liegt (Bern Brünnen: Abstellgleis 240 m vor Bümpliz Nord gehört zu Bümpliz Nord) – seit 21.11. (Daniel, V4c) | Avenches, Bern Brünnen | | Typvorlage (`vorlage`) bzw. Planfenster `s_min_fix`/`s_max_fix`, seitlich `d_lim_neben` (Avenches: Abstellanlage Süd ~100 m neben der Strecke ganz mit Prellböcken); **seit 2.12. (R5b, Rothrist Industriegleis Nord an Gl. 5, vorher Handlinien):** läuft eine Nebengleis-Strasse seitlich aus dem Plan und läge ihre innere Verzweigung auf der Ebene eines fremden Gleises, rückt sie auf die erste freie Ebene nach aussen (sonst unsichtbar Gleis auf Gleis), der Pfeil sitzt an ihrer Ecke; ein toter Stumpen an einer Weiche dieser Schräge beginnt an der Weiche und wird kartographisch gekürzt (`stumpen_diag_px` 18) – spurplan_schema `nebengleis_seitlich_aus` (Standard an) | HT1 | NE |

---

## 4. Region – Zusammensetzen der Pläne

| Nr | Regel | Art | alt | Code | Prüfung | aktiv |
|---|---|---|---|---|---|---|
| 4.1 | Verkettung: Pfeile/Abgänge kommen beim Nachbarplan an; Gleise zwischen zwei Plänen nach Strang verbunden, nie oberstes mit oberstem | Regel | 29./30.10., 3.11. | verkettung.py, netz_lage | V1–V3, S1–S3, T2–T4 | alle Regionen |
| 4.2 | Ein- und Zweispurwechsel erkennt der Code selbst; überzählige Gleise münden unter 60° ein | Regel | N5, W6, 29.10. | | V1 | alle Regionen |
| 4.3 | Reihenfolge wie die Karte (0.2): Paare ≥ 1,5 km auf der Karte, Umkehr ab 60 px ist Fehler; gleiche Höhe erlaubt; grob parallele Linien nur Seite quer zur gemeinsamen Richtung; Achse > 60° neben der Karte nur Hinweis | Regel | L2, L3a, 5.11. | lage_pruefung | L2, L3 | alle Regionen |
| 4.4 | Bahnhof liegt so, dass die Strecken am geradesten anschliessen, dann nach Kartenachse; Drehung frei (je Planseite eine Stimme), leicht gekippter Bahnhof ok; Kippen (≤ 8°) und leichte Schrägen nur im Regionalplan (16.11., F4) | Wunsch | N2, L3, 3./4.11. | lage_auto, lage_suche | Unruhe | LR (Suche) |
| 4.5 | Zwischen zwei Bahnhöfen eine gerade Strecke ohne Treppen; durchgehende Gleise einer Reihe auf Gleishöhe. Versatz auf der Strecke nur, wenn sonst Gleise kreuzen; sonst den Bahnhof leicht kippen (16.11., F3) | Wunsch | N3, N4, F2, F3, 7.4, R1b | `gerade_kette`, `kipp_max`, `schraeg_port` (21.11.: Ende fast auf der Portgeraden ≤ `schraeg_max` → schräge Gerade, Knick am Port; Paarung der Gleise zählt aufeinanderliegende Gleise wie eine Kreuzung, V4c Concise – Onnens; Seite egal; `kette_paarung` (23.11., V4d Riedbach – Bern Brünnen, Twann – Tüscherz): bei Doppelspur wählt der Bahnhof das Achsgleis, dessen Gleise an die des Nachbarn in der Kette anschliessen – kein Gleisabstand-Versatz auf der Strecke) | T7 | alle Regionen – Widerspruch 7.4 |
| 4.6 | Bündel zwischen zwei Plänen: parallele Pfeilpaare als Bündel verbunden, ein nötiger Versatz gilt fürs ganze Bündel | Regel | R1b | `buendel_andocken`, `pfeile_buendel` | QK, T7 | alle Regionen |
| 4.7 | Nebengleise und Spurwechsel auf freier Strecke bleiben im Regionalplan. **Ausnahme seit 24.11. (Daniel, Ortskenntnis Olten):** OSM-Stücke von Haupt-/Verbindungsgleisen, die als siding/yard getaggt sind, sind keine Nebengleise und werden nicht als Stumpen gezeichnet – südlich Olten zwischen Knick und Bornlinie (Ways 57016117/137216908, 137216810, 137216805/137713015) **Seit 16.12. (TG1 Teil 4, HT8b):** gilt auch in den Linien-Regionen (MOB, SZU, Vereina – vorher fehlte dort das Planfenster `<plan>_fenster.json`, `region_lauf.py` schreibt es jetzt wie `lauf.py`) und für Meterspur (`railway=narrow_gauge`; eine Strecke nimmt nur Gleise ihrer Spur, Farbe der Strecke nach «linienfarbe», 1.22). Nicht als Nebengleis dieser Strecke gezeichnet, sondern «unsicher» (bleibt HT8b offen): eine Anlage, die an einem Hauptgleis einer anderen Strecke hängt (gedacht für Verbindungen zu einer anderen Linie; Zweisimmen–Oeschseite 655293896 fällt fälschlich darunter: Ausweichgleis in der Kehre, die Streckengeometrie der Region schneidet die Kehre ab – Daniel 16.12. «kein Gleisdreieck»), oder die an einer Weiche endet, deren weitere Gleise nicht in den Daten der Region liegen (Selnau 110588719 zur Linie 720) – kein Prellbock, wo in Wirklichkeit ein Gleis weitergeht. | Regel | R9, D7, 16.12. | Lage-Datei `nebengleis_hand` (Wege, leere `pts` = weglassen); `region_lauf.py` (Fenster), `netz_lage.py` `_nebengleise` (`_spur`) | Prüfung 4, HT8b | alle Regionen |
| 4.8 | Bündel so legen, dass möglichst wenige Gleise kreuzen; echte Über-/Unterwerfung darf kreuzen | Wunsch | N6, F8 | | X | alle Regionen |
| 4.9 | Streckenlänge gestaucht (c0 + c1·km^p), Halte ≥ 60 px und gleichmässig über die Strecke verteilt | Wunsch | N10, F9, 4.11. | lage_auto | T8 | alle (gleichmässig: LR) |
| 4.10 | Perimeter = Vieleck; alles darin wird gezeichnet | Regel | N11, D10 | | fehlt | alle Regionen |
| 4.11 | **Ein Bauweg für alle Bahnhofspläne** (V4, 20.11., Folge von 0.9 und «alle Bahnhöfe gleich»): auch die NE-Bahnhöfe werden jeden Lauf aus dem Code gebaut (Kette wie run.sh inkl. Typvorlage, danach Beschriftungsrand); Pixelwerte in Ausnahmen (`x:`, `perrons_px`, `nummern_px`, `dkw_px`) gelten für den Warp ihres Baus (`<b>_warp_bezug.json`) und wandern mit der Streckenposition mit, wenn der Code den Plan streckt oder staucht. Der Regionalplan nimmt genau diesen Bahnhofplan (Schlüssel mit Umlaut als ae/oe/ue zuerst – seit 22.11., Zihlbrücke zeigte eine veraltete Fassung «zihlbrucke»). Bahnhöfe aus dem Workflow `plaene` (Neuchâtel, Vauseyon) nimmt der Regionalplan als `repo_bahnhoefe` mit allen Nebengleisen wie im Bahnhofplan, keine eigene Werkstatt-Fassung – seit 23.11. (V4f, Neuchâtel Ostkopf mit EKW 109 fehlte). **Eine Fassung je Bahnhof (Daniel 30.11.: «eine saubere Version für jeden gezeichneten Bahnhof … nicht mehrere unterschiedliche veraltete Varianten»):** keine Regionalvariante (heute noch `regional_rothrist`, `regional_olten_ost` in Region Olten), keine Vorschau-Doppelkarte; Bahnhofplan, Regionalplan, Inventur und Galerien zeigen denselben aktuellen Stand. **Eigener Bahnhofplan nur für Knoten (Daniel 30.11. 10:55):** Neuchâtel, Olten, Olten Hammer, Aarau (inkl. Güterbahnhof), Rothrist, Zofingen, Montreux, Montbovon, Zweisimmen, Chamby, Giesshübel, Kerzers, Murten, Ins, Sagliains, Klosters Platz, Basel, Bern, Thun, Solothurn, Konolfingen; alle übrigen Betriebspunkte nur im Regionalplan (intern weiter derselbe Baustein, keine eigene Karte) | Regel | V4, V4f | region_olten_lauf `kette`, `repo_bahnhoefe`, spurplan_schema `PXW`, `px_mitfuehren`, feedback/bauen.py `karten.json` | Regression, G0, VR | alle Bahnhofspläne (seit E1 30.11.: keine Regionalvariante mehr – Rothrist nimmt den Bahnhofplan, Olten Ost und Auvernier je eine Fassung; Karten nur für die Knotenliste, `feedback/karten.json`; Ins/Murten/Kerzers-Karte = NE-Bau; keine Vorschau-Karten) |
| 4.12 | **Weniger Knicke vor festem Winkel** (seit 23.11., Daniel, V4d Muntelier vpkw): kommt eine Strecke schräg an einen Abzweig, wird im Regionalplan der Abgangswinkel dieser einen Weiche an die Strecke angepasst (z. B. ~40° statt 60°, ausgerundet, unter 90°), statt die Strecke knicken zu lassen oder den Knick an den Nachbarbahnhof zu schieben – in «einfachen Situationen» (nur diese eine Weiche ändert den Winkel). Kein starres Winkelraster im Regionalplan; 1.3 (einheitliche 60°-Diagonalen) gilt weiter für Weichenverbindungen im Bahnhofplan. | Wunsch | V4d | netz_lage `_stummel`/`_abgang_winkel`, lage_auto `place` (Kette ab der Weiche statt ab dem Stummelende, sonst wandert der Knick zum Nachbarbahnhof; Knoten-Ausgleich unverändert), Lage `abgang_winkel` (Standard an; `abgang_winkel_min` 20°, `_max` 75°, `_dmax` 40°): ein Gleis, Stummel = eine Weiche ab geradem Gleis, Kette mit inneren Bahnhöfen, kein Gleis des Plans im neuen Weg → Stummel entfällt, Strecke beginnt ausgerundet an der Weiche (seit 23.11. abends, Muntelier 60° → 42°, Sugiez auf der Geraden) | T7, W53 | Regionalpläne |
| 4.13 | **Jede Linie kommt mit Pfeil an** (seit 25.11., HT-R, Daniel): ein Abgang eines Bahnhofs, an den in der Region keine Strecke anschliesst (Ziel ausserhalb der Region), behält im Regionalplan Gleis und Pfeil wie im Bahnhofplan – Linie in Abgangsrichtung, Beschriftung «Linie … / Ort →» (schräg: neben dem Linienende, nicht über dem Bahnhofstitel); Güterverkehr schwarz (1.21). Testfall Giesshübel 717 nach Wiedikon (fehlte bis v185 ganz). | Regel | HT-R | netz_lage `FREI`, Lage `abgang_frei_pfeil` (Standard an) | HT6 | alle Regionen |
| 4.14 | **Strecke bis zum Planrand geradeaus** (seit 25.11., HT-R, Hinweis Daniel 20cc Giesshübel: «die Strecke müsste noch etwas länger geradeausgehen, damit die Strecke nach Binz nicht durch die Abstellanlage geht»): liegen Gleise des Bahnhofs weiter aussen als das Ende eines Streckengleises (Depot links des 713-Endes), läuft die Strecke im Regionalplan bis zum Planrand geradeaus weiter, erst dort folgt der Knick zum Nachbarn (Folge von 2.15 «Strecke ist Fixpunkt»; sonst gilt der Port am Gleisende, 18.10.). | Regel | HT-R | netz_lage `_gleise_aussen`/`port_xy`, Lage `abgang_planrand` (Standard an) | HT7 | alle Regionen |
| 4.15 | **Achsen-Gerüst** (seit 27.11., L1, Daniel: «keine Einzelbasteleien», «einfachste Lösung gerade auf gleicher Höhe»): durchgehende Strecken sind Achsen über die Knoten hinweg – an jedem Knoten laufen die zwei Ketten weiter, die im Bahnhofplan links/rechts gegenüberliegen (gleiche Linie bevorzugt; Abzweig ohne Plan: > 150°). Geteilt wird eine Achse nur, wo die Geografie stark knickt (> 75° oder Abweichung von der Sehne > 0,35); Geografie gibt sonst nur Reihenfolge und Seite (0.2, 4.3). Richtung je Abschnitt = Luftlinie, gerundet auf 15°; ein von Hand gedrehter Knoten (Lage `drehung`) gibt seinem Abschnitt die Richtung. **Drehung jedes Knotenbahnhofs und Richtung jeder Kette kommen aus dem Abschnitt** – keine Einzeldrehung je Bahnhof; die Lagesuche dreht ganze Abschnitte (eine Stellschraube je Abschnitt). Testfall Region SZU: Selnau auf gleicher Höhe wie der Ausgang Giesshübel (v189 Stufe 130 px). | Regel | L1 | lage_auto `achsen` (Lage `achsen`, Standard an – aus nur zum Vergleich; `achs_schritt` 15, `achs_knick` 75, `achs_abw` 0.35, `achs_paar_min` 100, `achs_paar_abzweig` 150), lage_suche (Abschnitte aus `achsen_auto`) | Unruhe, L2/L3 | Regionalpläne mit Lage `auto` (MOB, Vereina, SZU, NE); Olten: fehlt (Handlage, Schritt L1 Teil 2) |
| 4.16 | **Seitliche Abgänge laufen ins Bündel ihrer Strecke** (seit 2.12., R5c, Daniel zu Rothrist West: «die Linien sind ab der Verzweigung in Rothrist separat»): hat eine Strecke mehr Gleise, als aus einer Austrittsrichtung des Bahnhofs ankommen, und fehlt dort eine ihrer Linien, gehören die seitlichen Abgänge dieser Linie mit ins Bündel – sie laufen vom Abgang in ihrer Richtung auf eine eigene Spur neben dem Bündel (der weiter vorn liegende Abgang auf die nähere Spur, keine Kreuzung der Zuläufe; Kreuzungen mit Bahnhofsgleisen nach OSM-Ebene wie R5). Am Abzweig trennen sich die Linien ohne Weiche, ausser OSM hat eine. Ein Abgang ohne Plan gerade hinter dem Abzweig übernimmt die Querlage seiner Gleise dort (kein Versatz vor dem Planrand). Vorher blieben die Abgänge freie Pfeile und die Strecke fächerte am Abzweig in beide Linien auf (Phantom-Weichen). | Regel | R5c | netz_lage Anker `zu` / `route_geom` (Lage `zulauf_seitlich`, Standard an), `abgang_querlage` (Standard an) | HT, G0 | alle Regionen (greift heute nur Rothrist West) |

---

## 5. Wünsche – Gütemasse, die der Code verbessern darf

Ein Wunsch ist kein Fehler, sondern eine Messzahl je Plan (kleiner = ruhiger). **Neu 13.11. (D. Eckenstein):** der Code darf
Pläne verändern, um diese Zahlen zu senken – auch abgenommene –, und der Vergleich wertet das als Verbesserung.

| Nr | Wunsch | Messung | Gewicht | Stand |
|---|---|---|---|---|
| 5.1 | Keine Treppen (hin und zurück ohne Anschluss dazwischen) | T7 Treppe (ruhe.py) | 8 | gemessen: Bahnhofspläne + Regionen |
| 5.2 | Keine unmotivierten Ecken (Knick > 8° mit kurzen Schenkeln, ohne Weiche/Gleiszahländerung) | T7 Ecke, Z | 4 | gemessen |
| 5.3 | **Weniger S-Kurven** (zwei Gegenknicke auf einem durchgehenden Gleis, auch über Planränder) | W53 (`wuensche.py`; Gleise über Planränder verkettet), E, F3 | 6 | gemessen alle Pläne (17.11.) |
| 5.4 | Parallele Bündel durch Knicke (QK) | QK | 6 | gemessen (alle Pläne) |
| 5.5 | **Gleichmässiger Bahnhofsabstand** im Regionalplan: Abstand je Strecke proportional zur gestauchten Distanz, Streuung klein | W55 (`wuensche.py`): Variationskoeffizient px / km^0,75 benachbarter Bahnhöfe, /10 | 3 | gemessen Regionalpläne (17.11.) |
| 5.6 | **Kurze Bahnhöfe:** Planlänge je Inhalt (Weichenachsen, Perrons) nahe am Median vergleichbarer Pläne; Anlass Onnens-Bonvillars, Rothrist, Tecknau | W56 (`wuensche.py`): Leerlänge (ohne Weiche/Perron/Gleisende ± 40 px, Ausfahrt 2 × 120 px frei) / 100 px | 3 | gemessen Bahnhofspläne (17.11.; Onnens 5, Rothrist 4, Tecknau 1) |
| 5.7 | Wenige Kreuzungen ohne Bauwerk | X | 2 | gemessen |
| 5.8 | Lage nahe an der Karte (Drehung, Achse) | L3a | 0 (Hinweis) | gemessen |
| 5.9 | **Kurze Nebengleise** (20.11.): Neben-, Abstell- und Anschlussgleise ohne Perron/Nummer so kurz wie nötig, Reihenfolge der Weichen bleibt | W59 (`wuensche.py`): seit 23.11. nur **leere** Länge – gerades Stück eines dünnen Gleises zwischen zwei Ereignissen des Plans (Weiche/Knick/Ende irgendeines Gleises) über 80 px, Summe / 100 px (Daniel 21.11.: Cornaux «gut gedrängt» = 0, Onnens «eher zu lang»); seit 23.11. abends zählt ein Perron ≤ 40 px quer daneben als Inhalt (Gleis längs Perron nicht leer, Perronenden = Ereignisse; Travers/Galmiz/Avenches). Kürzen: cfg `leer_max` (px, `spurplan_warp.py`: leerer Abschnitt zwischen zwei Segmentgrenzen – Weiche, Gleisende, Abgang – höchstens so breit, Mindestbreiten bleiben, übrige Abschnitte nicht stärker gestaucht als ohne; seit 23.11. spät); Hand-Linien mit `x:` wandern nicht mit → relativ zu einem Knoten (`n:<id>±px`) schreiben | 0 (nur Messung, Gewicht entscheidet Daniel) | gemessen Bahnhofspläne (V4, 20.11.); `leer_max`: Onnens-Bonvillars 120 (Daniels Wahl 21.11.), Rothrist 150, Tecknau 90, Olten Hammer 150 (Daniel 23.11.: «die drei sollten auch gekürzt werden»; Olten Hammer seit 24.11., V4g: im Regionalplan bleibt das Ende Seite Olten, wo es war – Mitte in `olten_region_lage.json` verschoben –, sonst wird die freie Strecke länger und das Nebengleis südlich Olten schlauft über Gl. 3, G0 GS); Hand-Linien-Pläne kürzen im Override: Colombier Abstellgleis 706 (23.11., 232 → 120 px leer) |
| 5.10 | **Ebenenwechsel in Hauptgleisen** (seit 10.12., Daniel P2 Teil A: «Mehr Wechsel wegen Perrons ist ok, mir gefallen die Zwischengeraden viel weniger und insgesamt die Längenentwicklung»): zusätzliche Wechsel, die der Platz für Perrons (1.7/1.17) erzwingt, sind in Ordnung; Zwischengeraden (1.9) und Planlänge (5.6, 4.9) wiegen schwerer | Ebenenwechsel (`pilot/vergleich.py`, Ringe) | 0 (Hinweis) | gemessen: Pilot SAT |

**Vergleich (Regression) – neue Einordnung:** ein geänderter Plan ist
- **Fehler**, wenn eine Regel neu verletzt ist (Topologie, V-, T-, G-Befunde) – egal was sonst besser wird;
  **Abbruch eines Code-Versuchs (seit 16.12., Daniel: «nicht sofort, ja»):** nur ein **neuer Topologiefehler** bricht ab (loses oder nicht angebundenes Gleis, Einmündung ohne OSM-Verbindung, Kreuzung ohne Grund, Weiche/Spurwechsel zu viel oder fehlend) – auch in abgenommenen Plänen. Vorher **eine Runde** Ursache im Code suchen; die Korrektur gilt für alle Pläne (kein Override, kein Schalter, keine Ortsausnahme), danach Messung über alle Pläne. Bleibt ein neuer Topologiefehler, wird der Versuch zurückgestellt (Reserveliste `IDEEN_REVIEW.md`), keine zweite Runde. «Anders gezeichnet» allein (Verlauf, Ebene, Länge) ist kein Abbruchgrund: Vorher/Nachher an Daniel, er sagt «besser» oder «nein»;
- **besser**, wenn keine Regel neu verletzt ist und die Wunsch-Summe sinkt → Differenzbild an Daniel als «Vorschlag: wurde
  besser», er bestätigt kurz (Vorgabe 6.11.); bei abgenommenen Plänen nimmt er neu ab;
- **gleichwertig**, wenn Regeln und Wünsche gleich bleiben → Differenzbild ansehen (Fallstrick: neu erfundene Weiche);
- **schlechter**, wenn die Wunsch-Summe steigt → nur mit Begründung im Nachtrag.
- **egal (nicht melden)**: Verschiebung als Block – ein ganzer Abschnitt oder Bahnhof parallel um wenige px versetzt, Form und Topologie gleich (seit 23.11., Daniel: «für Leser:innen nicht wahrnehmbar»). Im Bericht nicht aufführen; gemeldet werden nur Formänderungen (Knick, Versatz, Länge, Gleis/Weiche).

E9 (abgenommene Pläne dürfen sich nur ohne Topologieänderung ändern) bleibt und ist hier enthalten. **Abnahme = Vergleichsbasis, kein Einfrieren** (13.11.): auch abgenommene und bisher feste Pläne (NE, Basel, Bern, Referenzen) werden aus dem Code erzeugt; der Vergleich zeigt «besser» oder «Fehler».

---

## 6. Ausnahmen je Ort

**Entscheid 13.11.:** Overrides nur für Ortswissen, das nicht in OSM/SBB-Daten steht (z. B. Perronlage Galmiz) – nie für Geometrie oder Topologie; keine Handzeichnung (alt P3 «zuerst Override je Bahnhof», B18 «Handzeichnung, wo die Automatik scheitert» aufgehoben). Ausnahmen sind Daten, keine Regeln: `spurplan/bahnhoefe/*_override.json`, `regionen/*/region.json` (Optionen je Bahnhof),
Werkstatt-Overrides Olten/NE. Jede Ausnahme nennt Regel und Grund; Ziel ist, dass die Liste schrumpft (Hauptgleisweichen,
Topologie und Perronlage nie per Override, Vorgabe Daniel). Bekannte Einzelentscheide: Olten Ost 60° gedreht (E12),
Galmiz Perron südlich / Kreuzungsgleis grün, Rothrist Detailvariante (E11), Kerzers X.
**OSM-Lücken (seit 15.12., TG1, Daniel 15.12. «Lücken als Ortswissen»):** der Graph verbindet nur über gemeinsame OSM-Knoten; die
geometrische Lückenschliessung (alt R27: Ende < 6 m vor einem Knoten in Verlängerung, Rothrist Gl. 1; R27b: erfundene Weiche an einem
Perrongleis-Ende neben dem Streckengleis, Susch Gl. 1) entfällt. Echte Lücken stehen als Ortswissen je Knoten in `spurplan/netz/osm_luecken.json`
(Liste aus dem Protokoll `TG1-LUECKE` aller Läufe, damit kein abgenommener Plan kippt); eine neue Lücke wird nicht geschlossen, sondern als
OSM-Befund gemeldet. Umsetzung (TG1 Chat 2, 15.12.): Liste mit 10 Lücken aus dem Protokoll (Rothrist 2, Bôle, Riedbach, Tüscherz,
Grandson, Chamby, Saanen, Rossinière, Sagliains); `spurplan_schema.py` schliesst nur noch, was in der Liste steht (die alte Geometrie
findet nur Kandidaten), ein Kandidat ausserhalb der Liste bleibt offen und erscheint als **OZ** auf der Karte «OSM-Verdacht»
(`bahnhofregister.py --luecken`); Pläne bleiben dabei byte-gleich.
**Liste (17.11.):** `spurplan/code/overrides_liste.py` → `ergebnisse/seite/overrides.md` (jeder Lauf `seite`), je Eintrag Art
(Ortswissen / Schalter / Typvorlage / Geometrie) und Grund. Stand 17.11.: 910 Einträge an 125 Orten – 245 Ortswissen,
351 Schalter, 126 Typvorlage (NE, fällt mit N2), 188 Geometrie (abbauen in V2/N1/N2). Herkunft je Plan steht im Kartenlabel
(«aus Code <Commit> <Datum>» / «fest seit <Datum>»; Referenzen Thun/Ins/Murten/Kerzers seit 20.11. ehrlich «fest seit», sie sind
Dateien). **OSM-Ausnahmen** (seit 20.11., VR): ein Befund der Karte «OSM-Verdacht», den Daniel als richtig bestätigt
(«B Ausnahme»), steht als `"<Code>:<Abk>": "<Entscheid, Datum>"` in `spurplan/netz/osm_ausnahmen.json` und wird nicht mehr
gemeldet; «A OSM korrigieren» heisst: in OSM beheben, nicht im Code umgehen. **HT-Ausnahmen** (seit 22.11., Courtepin): ein HT-Befund, den
Daniel als richtig bestätigt (Anlage real so, OSM unvollständig – z. B. Satellitenbild), steht in `spurplan/hauptgleis_ausnahmen.json`
(Plan, Regel, Lage, Grund); `hauptgleis.py` zählt ihn nicht mehr, zeigt ihn aber im Bericht als «Ausnahme». Eintrag nur auf Daniels Entscheid.


**Schalter je Ort** (seit 4.12., Kopf «SP»): ein Schalter, der in einem Plan anders steht als sein Standard im Code, braucht hier eine
Zeile mit Daniels Datum, sonst ist `regeln_lint` rot (S2). Die 62 Stellen vom 4.12. stehen als Altlast in `sperren_basis.json` und auf der
Karte «Schalter-Inventur», bis Daniel je Stelle entscheidet.

| Plan | Schalter | Wert | Grund | Daniel, Datum |
|--|--|--|--|--|

---

## 7. Offene Widersprüche – Entscheid Daniel

Keine offenen. Entschieden 13.11. abends: 7.1 (→ 1.5), 7.6 (→ 1.18); 16.11. (Karte «Fragen an Dani», je A): 7.2 (→ 1.10),
7.3 (→ 1.8), 7.4 (→ 4.5), 7.5 (→ 1.3, 4.4). Neue Widersprüche hier als Zeile 7.x eintragen und als Frage auf die Karte
(`spurplan/fragen/fragen.json`).

---

## Anhang: alte Nummern

Alte Nummern (B, N, E, R, V, F11, Regelkatalog T/L/S/W/A/F/D/Z/P) stehen in der Spalte «alt»; Prüf-Kürzel (G1–G8, T1–T8,
V-, S-, L-Befunde, Prüfstand Q/P/QK/F/K/Z/E/X/T/PF/D) bleiben die Namen der Prüfungen. Vollständige Herleitung:
`git show 3531393:spurplan/REGELN_ARCHIV_bis_2026-11-13.md`, Doc «Regelwerk Spurpläne» (Tabs «Untitled» und «Regelkatalog (Entwurf 24.10.)»).

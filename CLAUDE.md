# Arbeitsregeln für Claude in diesem Repo (topo-daten, Spurpläne D. Eckenstein)

1. **Regeln stehen nur in `spurplan/REGELN.md`** – an ihrer Stelle der Hierarchie (Ebenen 0–7), nie als datierter Abschnitt
   unten, nie in einer neuen md-Datei, nie nur in der Übergabe. Ein neuer Entscheid von Daniel ändert die passende Zeile oder
   fügt eine Zeile in der passenden Tabelle ein (Feld «alt»/«seit» mit Datum). Widersprüche → Abschnitt 7.
2. Übergabe-Nachträge (`spurplan/UEBERGABE.md` Abschnitt 6) verweisen auf die Regelnummer («REGELN 1.15»), statt die Regel
   auszuschreiben. `IDEEN_REVIEW.md` ist nur Backlog; was entschieden ist, wandert nach REGELN.md.
3. Neuer cfg-Schalter im Code → im selben Commit die Regel in REGELN.md nennen (Spalte «Code»). Ein Schalter gilt für **alle**
   Wege (Entscheid 13.11.: alle Bahnhöfe gleich); nur-Linien-Regionen-Schalter sind Altlast (Schritt V2).
4. Vor jedem Push: `python3 spurplan/code/regeln_lint.py` muss ohne Fehler laufen (Workflow `regeln` prüft es auch).
5. Arbeitsweise und Fahrplan: `spurplan/UEBERGABE.md` Abschnitt 0 und der eigene Schritt in Abschnitt 5 – nur diese lesen.
   Zuerst die Zugriffe holen (Repo mit Schreibrecht, Feedback-Seite/Datenbank), solange Daniel da ist. Nie abnehmen.
6. **Topologie-Vorrang (Daniel 29.11. 22:04, nach wiederholten Umwegen):** Solange die Topologie-Inventur (Schritt T0 in
   UEBERGABE Abschnitt 5) nicht leer oder jede Stelle von Daniel als Ausnahme bestätigt ist, wird **kein anderer Schritt**
   begonnen – auch nicht auf Wunsch eines Hinweises oder weil er klein ist. Neue Ideen kommen nach IDEEN_REVIEW.md.
   Ein Hinweis zu Topologie (Weiche/Spurwechsel zu viel oder fehlend, Kreuzung ohne Grund) wird nie mit «eingeplant» beantwortet,
   sondern kommt als Zeile in die Inventur-Liste. Keine Code-Änderung darf eine Variante wählen, die Topologie verschlechtert.
   Welche Schritte vor T0 laufen dürfen, steht seit 4.12. nur in `spurplan/schritte.json` (Daniel 4.12. 21:40: V2a, R5d, ID1c, dann T0).
   Seit 23.12. zählen die Stellen der Bahnhofpläne Basel und Bern nicht für das Ende von T0 (Daniel, Schritt BB1); sie bleiben in der Inventur.
   Nicht aktiv jagen, aber auch nicht ignorieren: Regeln aus T0 gelten dort weiter, und was dabei besser wird, ist willkommen.
7. **Kein Ausufern (Daniel 4.12. 21:30, nach R5→R5b/c/d):** Neue Schritte legt nur Daniel an; ein Rest aus einem Schritt wird eine
   Zeile in der Inventur oder in IDEEN_REVIEW.md, nie «Schritt Xb». Braucht ein Schritt eine Ausnahme, einen neuen Schalter, eine Änderung
   an einem Plan ausserhalb seiner Liste oder wird eine Prüfung schlechter: **anhalten und Daniel fragen, bevor Code entsteht oder gepusht
   wird.** Ein Schalter gilt für alle Pläne; nur-hier an/aus braucht eine Ausnahmezeile mit Daniels Datum in REGELN.md. Handlinien,
   Override-Schlüssel und Ausnahmen dürfen nur weniger werden. Die Sperren dazu baut Schritt V2a (UEBERGABE Abschnitt 5).

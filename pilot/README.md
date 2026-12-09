# Pilot P0 – SAT-Layout (Branch `pilot-sat`, nie nach main ohne Daniels Entscheid)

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

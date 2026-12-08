# Pilot P0 – SAT-Layout (Branch `pilot-sat`, nie nach main ohne Daniels Entscheid)

Schritt P0 (Daniel 6.12.2026, `spurplan/schritte.json`): Bahnhofpläne aus der Topologie mit einem Löser (CP-SAT, nach
Luteberget & Johansen «Drawing with SAT», 2021) zeichnen und neben dem heutigen Plan mit denselben Prüfungen vergleichen.

- `sat_layout.py` – Daten → Topologie-Graph → Richtung/Reihenfolge → CP-SAT-Layout → SVG mit ID-Schicht (Kopf der Datei erklärt die Stufen)
- `vergleich.py` – misst heutigen Plan und Pilot mit `spurplan/code/grundpruefung.py` und `id_topologie.py` (unverändert)
- `stationen.json` – Eingabe je Bahnhof: OSM-Ways und Knoten des heutigen Plans (bestimmen Umfang und Fenster), kein Override
- Workflow `.github/workflows/pilot.yml` – nur auf diesem Branch, schreibt nach Branch `ergebnisse-pilot`

Lokal: `python3 pilot/sat_layout.py konolfingen --osm schweiz_bahn.json.gz --out /tmp/pilot --zeit 90`

# Werkstatt

**Daten** der Regionen Olten (`olten/`) und Neuchâtel (`ne/`): OSM-Ausschnitte, Overrides, Achsen, Warps, Lage, feste Eingaben
und die Vorlage der Feedback-Seite (`olten/feedback/bauen.py`, `seite.html`). Der **Code** liegt nur in `spurplan/code/`.

- Bauen (macht der Workflow `seite`): `python3 spurplan/code/region_olten_lauf.py [--konfig spurplan/werkstatt/ne/region_ne.json] [--osm schweiz_bahn.json.gz]`
- Was je Ort von Hand gesetzt ist (Ortswissen, Schalter, Typvorlage, Geometrie): `python3 spurplan/code/overrides_liste.py`
- Die `*.svg` mit Datum im Namen (`2026101x_Region Olten Netzplan_*.svg`) und `*_spurplan_check.svg` sind alte Zwischenstände,
  nicht die aktuellen Pläne – die aktuellen liegen auf Branch `ergebnisse` (`ergebnisse/seite/plaene/`).

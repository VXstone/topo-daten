# topo-daten

Schematische Spur- und Netzpläne der Schweizer Bahn aus OpenStreetMap (Projekt «Topo Karte», D. Eckenstein).
Diese Datei sagt, **was wo liegt**. Was gilt, steht in `spurplan/REGELN.md`; was offen ist und wie gearbeitet wird, in
`spurplan/UEBERGABE.md`.

## Wo steht was

| Frage | Datei |
|---|---|
| Welche Regeln gelten für die Pläne? | `spurplan/REGELN.md` – einzige Quelle, Hierarchie Ebenen 0–7 |
| Wie arbeitet Claude, was ist der Stand, was kommt als Nächstes? | `spurplan/UEBERGABE.md` (Abschnitt 0, 2, 5) |
| Welche Schritte sind offen (maschinenlesbar, von Daniel bestätigt)? | `spurplan/schritte.json` |
| Arbeitsregeln für Claude in diesem Repo | `CLAUDE.md` |
| Ideen und gestrichene Schritte (nicht entschieden) | `spurplan/IDEEN_REVIEW.md` |
| Offene Fragen an Daniel | `spurplan/fragen/fragen.json` (Karte «Fragen an Dani» auf der Seite) |
| Frühere Fassungen von Übergabe, Regeln, Archiven | Git-Geschichte, z. B. `git show 3531393:spurplan/UEBERGABE.md` (Stand 6.12.2026 vor dem Aufräumen; dort auch `UEBERGABE_ARCHIV_*`, `REGELN_ARCHIV_bis_2026-11-13.md`, `spurplan/werkstatt/olten/spurplan_uebergabe.md`) |

## Ordner

| Ordner | Inhalt |
|---|---|
| `.github/workflows/` | `bahndaten` (monatlich OSM → Release `daten`), `vorbereitung` (SBB-Daten, Betriebspunkte, Ausschnitte → Release `vorbereitung`), `plaene` (Repo-Bahnhöfe), `regionen` (MOB, Vereina, SZU; nach Code-Änderung von Hand starten), `seite` (Regionen Olten/NE, alle Prüfungen, Feedback-Seite, Urteil), `pruefstand` (Bausteine × Drehungen), `regeln` (Lint und Sperren) |
| `skripte/`, `konfig/` | Datenaufbereitung: `umwandeln.py`, `ausschnitt.py`, `perrons_nachtragen.py` (fehlende Perrons in Werkstatt-Ausschnitte), `vorbereitung/*`, `konfig/regionen.json` (Vielecke der Regionen) |
| `spurplan/code/` | **aller Code**, eine Fassung für alle Pläne (Zeichnen, Lage, Prüfungen, Seite) – Überblick unten |
| `spurplan/bahnhoefe/` | Repo-Bahnhöfe (Neuchâtel, Vauseyon, Konolfingen, Solothurn): OSM-Ausschnitt, Override, Achse |
| `spurplan/werkstatt/olten`, `…/ne` | Daten der Regionen Olten und Neuchâtel: Ausschnitte, Overrides, Achsen, Warps, Lage, Feedback-Seiten-Vorlage (`olten/feedback/`) |
| `spurplan/regionen/` | Linien-Regionen MOB, Vereina, SZU (Optionen je Bahnhof, Basis) |
| `spurplan/netz/` | Bahnhofregister, OSM-Ausnahmen, Basis «veraltet» |
| `spurplan/vergleich/` | Zielbilder und Vergleichsstände (Szu, L1, F4a, Montreux) |
| `spurplan/fragen/`, `schalter_probe/` | Karte «Fragen an Dani», Bilder der Schalter-Inventur |
| `spurplan/*_basis.json`, `*_ausnahmen.json`, `*_faelle/` | Basen und Prüffälle der Sperren (G0, HT, Prüfstand, Sperren V2a) |
| `spurplan/abnahmen.json`, `veroeffentlicht.json`, `regression_ok.json` | Abnahmen (Export der Seite), live veröffentlichte Fassung, von Daniel bestätigte Regressionen |
| `spurplan/hinweise*.json`, `topologie_hinweise.json`, `topologie_ausnahmen.json` | Hinweis-Exporte, Topologie-Pins als Inventurzeilen, bestätigte Ausnahmen |
| Branch `ergebnisse` | Ausgabe der Workflows: `ergebnisse/seite/` (Seite, Pläne, alle Prüfberichte), `ergebnisse/pruefstand/`, `ergebnisse/region_*` |

## Code-Überblick (`spurplan/code/`)

| Bereich | Dateien |
|---|---|
| Bahnhofplan zeichnen | `spurplan_schema.py` (Kern), `vorlage.py` (Typvorlagen), `spurplan_warp.py`, `kreuzungsbahnhof.py`, `lauf.py` |
| Regionalplan | `netz_lage.py` (Strecken, Abgänge, Anker), `lage_auto.py`, `lage_suche.py`, `region_olten_lauf.py`, `region_lauf.py`, `region_vorbereiten.py`, `region_geometrie.py` |
| Topologie | `topologie_register.py`, `topologie_orte.py`, `topologie_linien.py`, `straenge.py`, `doppelspur.py` |
| Prüfungen | `grundpruefung.py` (G0), `hauptgleis.py`/`hauptgleis_region.py` (HT), `osm_ids.py` (ID-Schicht, GS/GW), `id_topologie.py` (GG/HT auf IDs, ID1c), `osm_kreuzungen.py`, `osm_abgleich.py`, `regel_pruefung.py`, `zwischengeraden.py`, `planrand_pruefung.py`, `blaupausen_pruefstand.py` (+ `pruefstand_*`) |
| Inventur, Urteil, Sperren | `topologie_inventur.py`, `urteil.py` (veröffentlichbar?), `regeln_lint.py`, `schalter_inventur.py`, `schalter_probe.py`, `overrides_liste.py`, `wirkung.py` |
| Seite | `werkstatt/olten/feedback/bauen.py` + `seite.html`, `ausschnitte.py`, `diff_bild.py`, `fragen_bauen.py`, `schalter_karte.py` |

## Artefakte auf claude.ai (privat bei Daniel)

| Artefakt | Zweck |
|---|---|
| Spurplan-Feedback (https://claude.ai/artifact/CKejJqUWnbF6D6EXgA5Nvv) | alle Pläne, Pins (DB `feedback`), Abnahmen (DB `abnahme`), Inventur- und Schalter-Karten |
| Topologie-Eichung (https://claude.ai/artifact/XwgA8vup4UwBVirs18Ln3D) | Stichproben je Fehlerart, Daniels Urteil (DB `urteile`: e… = 30.11., i… = 6.12.) |
| Topologie-Inventur – Bilder (https://claude.ai/artifact/2ghwFBVajKhEAgXFa1AFrZ) | Galerie der Inventur-Stellen, Stand 29.11. (veraltet; die aktuelle Inventur steht als Karte auf der Feedback-Seite) |
| Regression Spurpläne 6.11. (https://claude.ai/artifact/P88qVKqSjntvYvJCgchdDv) | veraltet, nur Geschichte |

## Daten (Releases)

| Release / Datei | Inhalt |
|---|---|
| `daten/schweiz_bahn.json.gz` | alle Bahnelemente der Schweiz im Format von Overpass `out geom;` (Geofabrik, monatlich am 2.) |
| `daten/bahn_schweiz.osm.pbf` | dasselbe als PBF |
| `vorbereitung/*` | Betriebspunkte (SBB + OSM), Gleisnummern (SBB vor OSM), Perronkanten, Ausschnitte je Region/Betriebspunkt, Änderungen zum Vormonat |
| `stand.json` (im Repo) | Zeitpunkt, OSM-Stand, Ergebnis jedes Vorbereitungsschritts |

Holen: `curl -sSL -o schweiz_bahn.json.gz https://github.com/VXstone/topo-daten/releases/download/daten/schweiz_bahn.json.gz`
(in Claude-Sitzungen: `gh api -H 'Accept: application/octet-stream' repos/VXstone/topo-daten/releases/assets/<id>`).
Ausschnitt: `python3 skripte/ausschnitt.py schweiz_bahn.json.gz out.json name=S,W,N,E` (`--alles` inkl. Signale/Tram, `--flach`
direkte Overpass-Antwort). SBB-Datensätze: `perronoberflache`, `21196_behig-haltekantepunkt`, `linie-mit-betriebspunkten` (data.sbb.ch).

Grenzen: der Geofabrik-Extrakt endet an der Landesgrenze; Streckenrelationen fehlen (Liniennummern aus `ref` der Gleise).

Daten © OpenStreetMap-Mitwirkende, Lizenz ODbL.

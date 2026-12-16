#!/bin/bash
# Lokaler Nachbau der Workflows plaene + regionen + seite (bis Inventur), TG1 Chat 4 (16.12.2026). Daten aus Release «daten»
# nach /tmp/daten (gh api …/releases/assets/<id>, schweiz_bahn.json.gz + perronoberflache.geojson.gz); Basis lokal = CI.
#   lokal_seite.sh REPO OUT [voll|schnell]
# voll: lauf.py (alle Bahnhöfe) + region_lauf.py (alle Linien-Regionen) lokal; schnell: diese aus origin/ergebnisse.
set -u
REPO=$1; OUT=$2; MODUS=${3:-voll}
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VBJS=/nicht-vorhanden
OSM=/tmp/daten/schweiz_bahn.json.gz; PO=/tmp/daten/perronoberflache.geojson.gz
cd "$REPO" || exit 1
rm -rf "$OUT" /tmp/seite; mkdir -p "$OUT" /tmp/seite
FB=spurplan/werkstatt/olten/feedback
ERG=$REPO/ergebnisse
if [ "$MODUS" = voll ]; then
  rm -rf "$ERG"; mkdir -p "$ERG"
  SBB_PO=$PO python3 spurplan/code/lauf.py > "$OUT/plaene_log.txt" 2>&1
  for r in $(ls spurplan/regionen); do mkdir -p ergebnisse/region_$r
    TG1_LUECKEN="$ERG/region_$r/tg1_luecken.jsonl" python3 spurplan/code/region_lauf.py "$r" --daten $OSM > "$OUT/region_${r}_log.txt" 2>&1; done
  src() { cat "$ERG/${1#ergebnisse/}" 2>/dev/null; }
  regs() { ls -d "$ERG"/region_* 2>/dev/null | sed "s#$ERG#ergebnisse#"; }
  lsr() { ls "$ERG/${1#ergebnisse/}" 2>/dev/null | sed "s#^#$1/#"; }
else
  src() { git show origin/ergebnisse:$1 2>/dev/null; }
  regs() { git ls-tree --name-only origin/ergebnisse ergebnisse/ | grep '/region_'; }
  lsr() { git ls-tree --name-only origin/ergebnisse $1/; }
fi
: > /tmp/tg1_luecken_regionen.jsonl
for r in $(regs); do k=$(basename $r)
  src $r/region.svg > $FB/$k.svg || rm -f $FB/$k.svg
  src $r/bericht.json > $FB/${k}_bericht.json || rm -f $FB/${k}_bericht.json
  rr=${k#region_}; mkdir -p $FB/regionen/$rr
  for f in $(lsr $r | grep '_spurplan.svg$'); do src $f > $FB/regionen/$rr/$(basename $f); done
  src $r/tg1_luecken.jsonl >> /tmp/tg1_luecken_regionen.jsonl
done
src ergebnisse/bericht.json > $FB/repo_bericht.json
for b in $(python3 -c "import json;print(' '.join(k for k in json.load(open('spurplan/bahnhoefe.json')) if not k.startswith('_')))"); do
  src ergebnisse/$b/spurplan.svg > $FB/repo_$b.svg || rm -f $FB/repo_$b.svg
  src ergebnisse/$b/netz.json > $FB/repo_${b}_netz.json || rm -f $FB/repo_${b}_netz.json
done
python3 spurplan/code/region_olten_lauf.py --osm $OSM --bericht /tmp/seite/region_olten.json > "$OUT/region_olten_log.txt" 2>&1
python3 spurplan/code/region_olten_lauf.py --konfig spurplan/werkstatt/ne/region_ne.json --bericht /tmp/seite/region_ne.json > "$OUT/region_ne_log.txt" 2>&1
( cd spurplan/werkstatt/olten && PLAENE_DIR=/tmp/seite/plaene python3 feedback/bauen.py "Region Olten" feedback/region.svg > /tmp/seite/log.txt 2>&1 )
mkdir -p /tmp/seite/netz
for f in $FB/repo_*_netz.json; do [ -f "$f" ] || continue; b=$(basename $f _netz.json); cp $f /tmp/seite/netz/${b#repo_}.json; done
for d in spurplan/werkstatt/olten spurplan/werkstatt/ne; do for f in $d/*_netz.json; do [ -f "$f" ] || continue; cp $f /tmp/seite/netz/$(basename $f _netz.json).json; done; done
for r in $(regs); do rr=$(basename $r); rr=${rr#region_}
  for f in $(lsr $r | grep '_netz.json$'); do src $f > /tmp/seite/netz/${rr}__$(basename $f _netz.json).json; done; done
python3 spurplan/code/grundpruefung.py --alle /tmp/seite/plaene --netz-dir /tmp/seite/netz --out /tmp/seite/grundpruefung --basis spurplan/grundpruefung_basis.json > /tmp/seite/grundpruefung_log.txt 2>&1
python3 spurplan/code/hauptgleis.py --alle /tmp/seite/plaene --netz-dir /tmp/seite/netz --osm $OSM --out /tmp/seite/hauptgleis --basis spurplan/hauptgleis_basis.json > /tmp/seite/hauptgleis_log.txt 2>&1
python3 spurplan/code/osm_ids.py --alle /tmp/seite/plaene --osm $OSM --out /tmp/seite/osm_ids > /tmp/seite/osm_ids_log.txt 2>&1
python3 spurplan/code/id_topologie.py --alle /tmp/seite/plaene --osm $OSM --out /tmp/seite/id_topologie > /tmp/seite/id_topologie_log.txt 2>&1
for r in $(regs); do rr=$(basename $r); src $r/topologie.json > /tmp/seite/topologie_$rr.json || rm -f /tmp/seite/topologie_$rr.json; done
T=$(ls /tmp/seite/topologie_region*.json 2>/dev/null | paste -sd, -)
python3 spurplan/code/topologie_inventur.py --grund /tmp/seite/grundpruefung --ht /tmp/seite/hauptgleis --topo "$T" \
  --ausnahmen spurplan/topologie_ausnahmen.json --hinweise spurplan/topologie_hinweise.json --ids /tmp/seite/osm_ids --idtopo /tmp/seite/id_topologie --out /tmp/seite/topologie_inventur >> /tmp/seite/log.txt 2>&1
cp -r /tmp/seite "$OUT/seite"
git -C "$REPO" checkout -q -- spurplan/werkstatt 2>/dev/null; git -C "$REPO" clean -fdq spurplan/werkstatt 2>/dev/null
python3 -c "import json;d=json.load(open('$OUT/seite/topologie_inventur/inventur.json'));print('Inventur offen', sum(1 for z in d['zeilen'] if z.get('status','offen')=='offen'))"

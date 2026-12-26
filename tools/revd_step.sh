#!/bin/sh
# Refresh board STEP exports and check approximate mechanical fits using build123d.
set -eu
cd "$(dirname "$0")/.."
cad=${SCIENCE_PYTHON:-out/tools/cadenv/bin/python}
if [ ! -x "$cad" ]; then cad=python3; fi
mkdir -p out/revd/third-party/3dmodels reports/rev-e
ln -sfn "$PWD/hardware/lib/espressif/3dmodels" out/revd/third-party/3dmodels/com_github_espressif_kicad-libraries
for board in core dock-base dock-contact; do
    folder=dock
    if [ "$board" = core ]; then folder=core; fi
    dest="mechanical/$folder/maratus-$board-pcb.step"
    kicad-cli pcb export step -f -D KICAD9_3RD_PARTY="$PWD/out/revd/third-party" \
        --subst-models --no-dnp -o "$dest" "hardware/$board/maratus-$board.kicad_pcb"
    sed -i 's/[[:blank:]]*$//' "$dest"
done
"$cad" tools/revd_mechanics.py > out/revd/mechlog
"$cad" tools/check_insertion.py > reports/rev-e/insertion.txt
cat reports/rev-e/insertion.txt
"$cad" tools/reve_keying.py > reports/rev-e/keying.txt
cat reports/rev-e/keying.txt
# Keep the unversioned CAD viewing directory in sync with the printable kit.
tile=out/revd/mechanical/dock-lens-tile
python3 tools/reve_mesh.py "$tile" > reports/rev-e/mesh.txt
cat reports/rev-e/mesh.txt
mkdir -p mechanical/dock-lens-tile
for step in "$tile"/*.step; do sed -i 's/[[:blank:]]*$//' "$step"; done
cp "$tile"/*.step "$tile"/*.stl "$tile"/scene.json mechanical/dock-lens-tile/
mkdir -p mechanical/dock-lens-tile/usb-lock-set
cp "$tile"/usb-lock-set/*.stl mechanical/dock-lens-tile/usb-lock-set/
for part in usb-lock filler-lan lan-plug shell plate light-ring; do
    cp "out/revd/mechanical/dock-lens-tile/$part.stl" "mechanical/dock/maratus-rev-e-$part.stl"
done
grep -E 'board model|parts reach|no overlap|docked:' out/revd/mechlog > reports/rev-e/mechanical.txt
cat reports/rev-e/mechanical.txt

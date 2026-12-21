#!/bin/sh
# Refresh board STEP exports and check approximate mechanical fits using build123d.
set -eu
cd "$(dirname "$0")/.."
cad=${SCIENCE_PYTHON:-out/tools/cadenv/bin/python}
if [ ! -x "$cad" ]; then cad=python3; fi
mkdir -p out/revc/third-party/3dmodels reports/rev-c
ln -sfn "$PWD/hardware/lib/espressif/3dmodels" out/revc/third-party/3dmodels/com_github_espressif_kicad-libraries
for board in core dock-base dock-contact; do
    folder=dock
    if [ "$board" = core ]; then folder=core; fi
    dest="mechanical/$folder/maratus-$board-pcb.step"
    kicad-cli pcb export step -f -D KICAD9_3RD_PARTY="$PWD/out/revc/third-party" \
        --subst-models --no-dnp -o "$dest" "hardware/$board/maratus-$board.kicad_pcb"
    sed -i 's/[[:blank:]]*$//' "$dest"
done
"$cad" tools/revc_mechanics.py > out/revc/mechlog
cp out/revc/mechanical/dock-lens-tile/drawer.stl mechanical/dock/maratus-rev-c-drawer.stl
grep -E 'board model|parts reach|no overlap|docked:' out/revc/mechlog > reports/rev-c/mechanical.txt
cat reports/rev-c/mechanical.txt

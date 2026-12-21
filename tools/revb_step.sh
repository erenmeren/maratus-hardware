#!/bin/sh
# Refresh board STEP exports and check approximate mechanical fits using build123d.
set -eu
cd "$(dirname "$0")/.."
cad=${SCIENCE_PYTHON:-out/tools/cadenv/bin/python}
if [ ! -x "$cad" ]; then cad=python3; fi
mkdir -p out/revb/third-party/3dmodels
ln -sfn "$PWD/hardware/lib/espressif/3dmodels" out/revb/third-party/3dmodels/com_github_espressif_kicad-libraries
for board in core dock-base dock-contact; do
    folder=dock
    if [ "$board" = core ]; then folder=core; fi
    dest="mechanical/$folder/maratus-$board-pcb.step"
    kicad-cli pcb export step -f -D KICAD9_3RD_PARTY="$PWD/out/revb/third-party" \
        --subst-models --no-dnp -o "$dest" "hardware/$board/maratus-$board.kicad_pcb"
    sed -i 's/[[:blank:]]*$//' "$dest"
done
"$cad" tools/revb_mechanics.py > out/revb/mechlog
grep -E 'board model|parts reach|no overlap|docked:' out/revb/mechlog > reports/rev-b/mechanical.txt
cat reports/rev-b/mechanical.txt

#!/bin/sh
# Rev B. Keep larger raw reports, Gerbers and waveform data under out/.
set -eu
cd "$(dirname "$0")/.."
mkdir -p out/revb reports/rev-b
science=${SCIENCE_PYTHON:-out/tools/cadenv/bin/python}
if [ ! -x "$science" ]; then science=python3; fi
export OPENBLAS_NUM_THREADS=1
run_check() {
    name=$1
    shift
    "$@" > "out/revb/$name.txt" || { cat "out/revb/$name.txt"; exit 1; }
    cp "out/revb/$name.txt" "reports/rev-b/$name.txt"
    cat "out/revb/$name.txt"
}
run_check checks python3 tools/verify_revb.py
run_check dfm python3 tools/revb_dfm.py
for board in core dock-base dock-contact; do
    tag="-$board"
    if [ "$board" = core ]; then tag=; fi
    project=hardware/$board/maratus-$board
    kicad-cli sch erc --severity-all --exit-code-violations -o "reports/erc$tag.rpt" "$project.kicad_sch"
    kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --severity-all \
        --exit-code-violations -o "reports/drc$tag.rpt" "$project.kicad_pcb"
done
run_check power python3 tools/revb_power.py
run_check impedance "$science" tools/revb_impedance.py

#!/bin/sh
# Reproduce the saved KiCad projects with no generated board, schematic or
# project library as input. Installed KiCad libraries and submodule are shared.
set -eu
cd "$(dirname "$0")/.."
src=$PWD
mkdir -p out/revd
work=$(mktemp -d "$src/out/revd/rebuild-XXXXXXXX")
mkdir -p "$work"/hardware/lib/maratus "$work"/reports
# Use the working files, including unstaged edits to tracked paths.
git ls-files -z -- tools hardware/inputs hardware/lib/maratus/.gitkeep \
    'hardware/*/*.kicad_pro' 'hardware/*/*.kicad_dru' hardware/core/fp-lib-table \
    hardware/core/sym-lib-table docs/reference |
    tar --null -T - -cf - | tar -xf - -C "$work"
ln -s "$src/hardware/lib/espressif" "$work/hardware/lib/espressif"
cd "$work"
log=$work/rebuild.log
trap 'if [ "$?" != 0 ]; then echo "See $log" >&2; fi' EXIT
python3 tools/dock_sch.py >"$log" 2>&1
python3 tools/sch.py gen >>"$log" 2>&1
python3 tools/pcb.py finish >>"$log" 2>&1
python3 tools/dock_pcb.py finish >>"$log" 2>&1
for file in "$src"/hardware/*/*.kicad_pcb "$src"/hardware/*/*.kicad_sch \
            "$src"/hardware/lib/maratus/maratus.kicad_sym \
            "$src"/hardware/lib/maratus/maratus.pretty/*.kicad_mod; do
    relative=${file#"$src"/}
    cmp "$relative" "$file"
    echo "PASS $relative"
done
echo "PASS byte comparison. Current generator, KiCad libraries and submodule."

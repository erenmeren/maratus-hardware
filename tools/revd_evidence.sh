#!/bin/sh
# Record inputs and handoff files only after completed checks. No approval is implied.
set -eu
cd "$(dirname "$0")/.."
out=reports/rev-e
for item in revision keying insertion mesh checks handoff dfm factory pinmap fpc netlist layout negative profile power light dock-heat panel hotplug \
    scope-selftest timing-selftest sections copper flash dock-paths impedance thermal thermal-stress housing \
    transient pdn em buck waveforms model-inputs mechanical; do
    test -s "$out/$item.txt" && ! grep -Eq '^FAILED|^FAIL ' "$out/$item.txt" || {
        echo "Incomplete results for $item" >&2
        exit 1
    }
done
grep -q '^Summary: 2 cut-outs solved' "$out/em.txt"
core_sha=$(sha256sum hardware/core/maratus-core.kicad_pcb | cut -d' ' -f1)
grep -Fxq "VDD_FLASH copper at 20 C. PCB SHA256 $core_sha" "$out/flash.txt" || {
    echo 'FLASH model input differs from the current Core PCB' >&2
    exit 1
}
for board in core dock-base dock-contact; do
    for suffix in gerber.zip bom.csv cpl.csv not-fitted.txt; do
        test -s "out/fab/rev-e/maratus-$board-$suffix"
    done
done
sha256sum hardware/*/*.kicad_pcb > "$out/boards.sha256"
sha256sum hardware/*/*.kicad_sch hardware/*/*.kicad_pro hardware/inputs/*.csv \
    hardware/*/*.kicad_dru hardware/lib/maratus/maratus.kicad_sym hardware/lib/maratus/maratus.pretty/*.kicad_mod \
    hardware/firmware-reference/revd_*.h tools/layout/*.place tools/layout/*.routes tools/layout/*.outline \
    > "$out/inputs.sha256"
sha256sum out/fab/rev-e/maratus-* out/fab/rev-e/manual.csv out/fab/rev-e/assembly.csv > out/fab/rev-e/preview.sha256
for part in usb-lock filler-lan lan-plug shell plate light-ring; do
    cmp "mechanical/dock/maratus-rev-e-$part.stl" "mechanical/dock-lens-tile/$part.stl"
done
sha256sum mechanical/dock/maratus-rev-e-*.stl mechanical/dock-lens-tile/maratus-dock-lens-tile-*.step \
    mechanical/core/maratus-core-pcb.step mechanical/dock/*-pcb.step > "$out/mechanical.sha256"

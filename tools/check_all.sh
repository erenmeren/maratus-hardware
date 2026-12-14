#!/bin/sh
# Every check of the Core in one go: writes the reports into reports/ and prints one line per check.
# From anywhere:  tools/check_all.sh      Exit code 1 when a check that should be clean is not.
# Known and expected: ERC exits 5 with 2 pin_to_pin warnings (CLAUDE.md, design-spec section 11); DRC has been
# clean since 2026-12-12 (the 6 courtyard violations of J1 under Promax's P1 went with it); read their lines.
cd "$(dirname "$0")/.." || exit 1
mkdir -p reports out/power
sch=hardware/core/maratus-core.kicad_sch
pcb=hardware/core/maratus-core.kicad_pcb
bad=0
run() {     # name, 1 = the exit code counts, pattern of the line to show, command...
    name=$1 counts=$2 show=$3
    shift 3
    "$@" > "out/check-$name.log" 2>&1
    code=$?
    [ "$counts" = 1 ] && [ "$code" != 0 ] && bad=1
    printf '%-10s exit %s  %s\n' "$name" "$code" "$(grep -h -E "$show" "out/check-$name.log" reports/"$name".rpt 2>/dev/null | tail -n 1)"
}
kicad-cli version
run erc 0 'ERC messages' kicad-cli sch erc --severity-all --exit-code-violations -o reports/erc.rpt "$sch"
run drc 0 'Found [0-9]+ violations' kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations -o reports/drc.rpt "$pcb"
printf '%-10s         %s\n' "" "$(grep -h -E 'unconnected|parity|Footprint errors' reports/drc.rpt | tr '\n' ' ')"
run pinmap 1 'FAIL|fail|ok ' python3 tools/check_pinmap.py
run netlist 1 'FAIL|fail|note: nets' python3 tools/check_netlist.py
run layout 1 '^Summary' python3 tools/check_layout.py --report reports/layout.rpt
run power 1 '^Summary' python3 tools/check_power.py --report reports/power.rpt
run impedance 1 '^Summary' out/tools/cadenv/bin/python tools/check_impedance.py --report reports/impedance.rpt
run thermal 1 'board mean .* over the room' python3 tools/check_thermal.py --report reports/thermal.rpt --png out/power/thermal.png
run transient 1 '^Summary' python3 tools/check_transient.py --report reports/transient.rpt
run pdn 1 '^Summary' python3 tools/check_pdn.py --report reports/pdn.rpt
run em 1 '^Summary' python3 tools/check_em.py --report reports/em.rpt
run buck 1 '^Summary' python3 tools/sim_buck.py --report reports/buck.rpt --png out/sim
exit $bad

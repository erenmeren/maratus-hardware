#!/bin/sh
# Rev E. Full run includes the ten original engineering checks with the current
# board inputs. A fast KiCad-only run is explicitly marked as partial.
set -eu
cd "$(dirname "$0")/.."
case ${1:-all} in
    all|digital) mode=${1:-all} ;;
    *) echo 'Usage: tools/check_all.sh [all|digital]' >&2; exit 2 ;;
esac
logs=out/revd/check
reports=reports/rev-e
mkdir -p "$logs" "$reports"
science=${SCIENCE_PYTHON:-out/tools/cadenv/bin/python}
if [ ! -x "$science" ]; then science=python3; fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
failed=0
run_check() {
    name=$1
    shift
    printf 'Checking %s\n' "$name"
    if "$@" >"$logs/$name.txt" 2>"$logs/$name.err"; then
        cp "$logs/$name.txt" "$reports/$name.txt"
        tail -n 1 "$reports/$name.txt"
    else
        failed=1
        printf 'FAILED %s, see %s/%s.*\n' "$name" "$logs" "$name" >&2
        tail -n 12 "$logs/$name.err" >&2
        # Do not leave a passing result from a previous invocation.
        { echo "FAILED $name"; cat "$logs/$name.txt" "$logs/$name.err"; } >"$reports/$name.txt"
    fi
}
run_check checks python3 tools/verify_revd.py
run_check handoff python3 tools/revd_handoff.py
run_check revision python3 tools/reve_checks.py
run_check dfm python3 tools/revd_dfm.py
run_check factory python3 tools/revd_factory.py
for board in core dock-base dock-contact; do
    tag="-$board"
    if [ "$board" = core ]; then tag=; fi
    project=hardware/$board/maratus-$board
    kicad-cli sch erc --severity-all --exit-code-violations -o "reports/erc$tag.rpt" "$project.kicad_sch" || failed=1
    kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --severity-all \
        --exit-code-violations -o "reports/drc$tag.rpt" "$project.kicad_pcb" || failed=1
done
run_check pinmap python3 tools/check_pinmap.py
run_check fpc python3 tools/revd_fpc.py
run_check netlist python3 tools/check_netlist.py
run_check layout python3 tools/check_layout.py
run_check negative python3 tools/test_revd_layout.py
if [ "$mode" = digital ]; then
    echo 'Partial run only. No thermal, power, field, converter or mechanical analysis.'
    exit "$failed"
fi
if cc -std=c11 -Wall -Wextra -Werror tools/test_revd_dock.c -o "$logs/test-dock"; then
    run_check profile "$logs/test-dock"
else
    failed=1
    echo 'FAILED host C compiler' >"$reports/profile.txt"
fi
run_check power python3 tools/revd_power.py
run_check panel python3 tools/revd_panel.py
run_check hotplug python3 tools/revd_hotplug.py
run_check scope-selftest python3 tools/revd_scope.py --selftest
run_check timing-selftest python3 tools/revd_timing.py --selftest
run_check sections "$science" tools/revd_impedance.py
run_check copper python3 tools/check_power.py
run_check flash python3 tools/revd_flash.py
run_check dock-paths python3 tools/revd_paths.py
run_check light python3 tools/revd_light.py
run_check dock-heat python3 tools/dock_heat.py
run_check impedance "$science" tools/check_impedance.py
run_check thermal python3 tools/check_thermal.py --png "$reports/thermal.png"
run_check thermal-stress python3 tools/check_thermal.py --stress --png "$reports/thermal-stress.png"
run_check housing python3 tools/revd_housing.py
run_check transient python3 tools/check_transient.py
run_check pdn python3 tools/check_pdn.py
run_check em python3 tools/check_em.py
sed -n '/[Ww]arning/p' "$logs/em.err" > "$reports/em-warnings.txt"
if grep -q '^Summary: 2 cut-outs solved' "$reports/em.txt"; then
    cp out/em/dsi-d1-inner.csv out/em/eth-tx-via.csv "$reports/"
else
    failed=1
fi
run_check buck python3 tools/sim_buck.py --png "$reports"
run_check waveforms python3 tools/revd_waveforms.py
run_check model-inputs python3 tools/revd_models.py
if [ "$failed" = 0 ]; then
    tools/revd_step.sh || failed=1
    if [ "$failed" = 0 ]; then tools/revd_evidence.sh || failed=1; fi
fi
echo 'Review reported exceptions, model limits and commissioning tests separately.'
exit "$failed"

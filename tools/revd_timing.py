#!/usr/bin/env python3
"""Review measured timing intervals. See docs/rev-e-bringup.md for endpoints.
Each input file is one unit and operating corner. No timing data is inferred.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path

# Minimum and maximum values in ns. Do not score typical-only parameters.
# ESP32-P4 hardware design guidelines Tables 2 and 5, and ESP32-C5-WROOM-1(U)
# power-up/reset and strap tables. IP101G R01 Tables 14, 17 and 18.
RULES = {
    'p4_stable': (50_000, None),
    'p4_reset': (1_000_000, None),
    'p4_strap_hold': (3_000_000, None),
    'c5_stable': (50_000, None),
    'c5_reset': (50_000, None),
    'c5_strap_hold': (3_000_000, None),
    'phy_power_spread': (0, 30_000_000),
    'phy_power_lead': (11_000_000, None),
    'phy_x1_lead': (10_000_000, None),
    'phy_reset': (10_000_000, None),
    'phy_strap_setup': (10_000, None),
    'phy_strap_hold': (2_630_000, None),
    'phy_clock_wait': (10_000_000, None),
    'rmii_tx_setup': (4, None),
    'rmii_tx_hold': (2, None),
    'rmii_rx_delay': (None, 12),
}
HEADER = ['metric', 'value_ns', 'uncertainty_ns']


def evaluate(stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != HEADER:
        raise ValueError('Expected ' + ','.join(HEADER))
    seen, notes = set(), []
    for row in reader:
        key = row['metric']
        if None in row or None in row.values() or key not in RULES:
            raise ValueError(f'Bad metric or row shape at line {reader.line_num}')
        try:
            value, err = (Decimal(row[k]) for k in HEADER[1:])
        except InvalidOperation as exc:
            raise ValueError(f'Invalid number at line {reader.line_num}') from exc
        if not (value.is_finite() and err.is_finite()) or err < 0 or value < 0:
            raise ValueError(f'Invalid interval at line {reader.line_num}')
        # Repeat rows for different observations. One excursion fails the group.
        seen.add(key)
        low, high = RULES[key]
        if ((low is not None and low > 0 and value - err < low) or
                (high is not None and value + err > high)):
            notes.append(f'REVIEW line {reader.line_num} {key} {value} ± {err} ns, bounds {RULES[key]}')
    for key in sorted(RULES.keys()-seen):
        notes.append(f'MISSING {key}')
    return notes


def selftest():
    sample = ','.join(HEADER)+'\n'
    for key,(low, high) in RULES.items():
        sample += f'{key},{low if high is None else high},0\n'
    assert not evaluate(StringIO(sample))
    for key,(low,high) in RULES.items():
        edge = low if high is None else high
        for interval in (f'{edge},0.01', f'{edge-1 if high is None else edge+1},0'):
            fail = evaluate(StringIO(sample + f'{key},{interval}\n'))
            assert len(fail) == 1 and key in fail[0], (key,fail)
    assert len(evaluate(StringIO(','.join(HEADER)+'\n'))) == len(RULES)
    for bad in ['p4_reset,nan,0','rmii_tx_hold,1,-1','unknown,1,0','phy_reset,2','phy_reset,2,0,0']:
        try:
            evaluate(StringIO(sample + bad+'\n'))
        except ValueError:
            continue
        raise AssertionError(bad)
    print(f'PASS synthetic timings only. {len(RULES)} limits, edge cases, uncertainty, repeated readings and missing metrics.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--selftest', action='store_true')
    mode.add_argument('records', type=Path, nargs='?')
    args = parser.parse_args()
    if args.selftest:
        selftest()
    else:
        with args.records.open(encoding='utf-8-sig',newline='') as stream:
            review = evaluate(stream)
        print(*review, sep='\n')
        print(f'{len(review)} items for review. Checks provided intervals only, not waveform quality or firmware.')
        raise SystemExit(int(bool(review)))

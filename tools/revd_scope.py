#!/usr/bin/env python3
"""Screen a steady-state scope export in SI units. See reports/rev-e/README.md."""
import argparse
import csv
import io
import math
from pathlib import Path

# Recommended operating ranges for samples at the devices. The Dock's VIN is held to USB's 5 V +/-5 %.
# TPS70933 and TPS2553 see VSAFE. VSAFE min is a 1 V line-regulation headroom screen.
# CC_3V3 range is a project target of ±5%. TPS2553 IN recommended max 6.5 V. EN thresholds refer to U10/U16 VDD, not the EN output.
# ESP32-P4 Table 5-2. IO4 and IO6 can operate down to 1.65 V in isolation.
# On Rev E they share the IP101GRI supply. Screen both ends of that rail
# to the project's tighter 3.135..3.465 V range (IP101G R01, Table 10).
RAILS = {'p4_v': (3., 3.6), 'c5_v': (3., 3.6), 'phy13_v': (3.135, 3.465),
         'phy31_v': (3.135, 3.465), 'dock_vin_v': (4.75, 5.25), 'vsafe_v': (4.3, 6.5), 'cc3_v': (3.135, 3.465),
         'io4_v': (3.135, 3.465), 'io6_v': (3.135, 3.465), 'hp_v': (.99, 1.30),
         'psram_v': (1.65, 1.95), 'mipi_v': (2.25, 2.75), 'usbphy_v': (2.97, 3.63)}


def read_voltage(value):
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("Non-finite sample")
    return n


def analyse(stream):
    rows = csv.DictReader(stream)
    fields = rows.fieldnames or []
    channels = [k for k in RAILS if k in fields]
    if (not channels or 'time_s' not in fields or len(set(fields)) != len(fields)
            or set(fields) - set(RAILS) - {'time_s'}):
        raise ValueError("Expected time_s and at least one unique channel from " + ", ".join(RAILS))
    # Per excursion, the first-to-last observed time is a lower bound on the
    # contiguous sampled run. Do not extrapolate across the capture boundary.
    runs = {}
    minima, maxima = {}, {}
    for key in channels:
        minima[key], maxima[key] = math.inf, -math.inf
        low, high = RAILS[key]
        for name, threshold, sign in [('below',low,-1), ('above',high,1)]:
            runs[key,name,threshold,sign] = [None,0,0.,0]
        if key in ('c5_v','p4_v'):
            runs[key,'reset-corner',2.9886,-1] = [None,0,0.,0]
        if key=='vsafe_v':
            runs[key,'abs-max',7.,1] = [None,0,0.,0]
    last, count, max_step = None, 0, 0.
    for row in rows:
        if None in row or None in row.values():
            raise ValueError('Inconsistent row length')
        t = read_voltage(row['time_s'])
        if last is not None:
            if t <= last:
                raise ValueError('Times must increase')
            max_step=max(max_step,t-last)
        count+=1
        last=t
        vals={k:read_voltage(row[k]) for k in channels}
        for k,v in vals.items():
            minima[k]=min(v,minima[k])
            maxima[k]=max(v,maxima[k])
        for (k,_,threshold,sign),r in runs.items():
            if (vals[k]-threshold)*sign > 0:
                if r[0] is None:
                    r[0]=t
                    r[1]+=1
                r[2]=max(r[2],t-r[0])
                r[3]+=1
            else:
                r[0]=None
    if count < 2:
        raise ValueError('Need at least two samples')
    result = [f'{count} samples, largest sample gap {max_step*1e6:.6g} us']
    for k in channels:
        result.append(f'{k} min {minima[k]:.6g} V max {maxima[k]:.6g} V')
    failed=False
    for (k,label,threshold,_),(_,events,length,n) in runs.items():
        if events:
            failed=True
            result.append(f'REVIEW {k} {label} {threshold:g} V, {events} runs, {n} samples, '
                          f'longest observed span {length*1e6:.6g} us')
    result.append('Only sampled values were checked. A single flagged sample has zero observed span. '
                  'No reset inference or measurement uncertainty correction.')
    return int(failed),result


def test():
    data='time_s,phy13_v,c5_v\n0,3.135,3\n1e-6,3.465,3.6\n'
    assert analyse(io.StringIO(data))[0]==0
    code,lines=analyse(io.StringIO(data+'2e-6,3.08,3.08\n7e-6,3.08,2.95\n8e-6,3.3,3.3\n'))
    assert code==1 and any('phy13_v below' in s and 'span 5 us' in s for s in lines)
    assert any('c5_v reset-corner' in s and 'span 0 us' in s for s in lines)
    assert analyse(io.StringIO('time_s,vsafe_v\n0,5\n1e-6,7.2\n'))[0]==1
    for key,(low,high) in RAILS.items():
        boundaries=f'time_s,{key}\n0,{low}\n1e-6,{high}\n'
        assert analyse(io.StringIO(boundaries))[0]==0, key
        for bad in (low-.001,high+.001):
            assert analyse(io.StringIO(boundaries+f'2e-6,{bad}\n'))[0]==1, key
    for bad in ('1e-6,3.3,3.3','2e-6,nan,3.3','2e-6,3.3'):
        try:
            analyse(io.StringIO(data+bad))
        except ValueError:
            continue
        raise AssertionError(bad)
    print(f"PASS synthetic data only. {len(RAILS)} rails, both limits, timing, reset corner and invalid samples.")


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('trace',type=Path,nargs='?')
    group.add_argument('--selftest',action='store_true')
    args=parser.parse_args()
    if args.selftest:
        test()
    else:
        with args.trace.open(encoding='utf-8-sig',newline='') as f:
            status,report=analyse(f)
        print(*report,sep='\n')
        raise SystemExit(status)

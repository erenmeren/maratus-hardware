"""Check the enclosure and Dock with STEP exported from the saved Rev E boards (build123d)."""
from pathlib import Path
import csv
import json

import enclosure
import dock_print

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/revd/mechanical'
# Clearance proxies (mm), only used for checking the occupied volume against the enclosure.
BOX = {'U1': (10.,10.,.9), 'U6': (2.,2.5,.9), 'U13': (3.,3.,1.),
       'U14': (1.5,1.5,.65), 'L401': (4.,4.,1.8), 'U19': (3.,3.,.8), 'LS701': (13.,13.,4.),
       'J2': (12.6,3.83,1.1),
       **{d:(2.5,1.,.6) for d in ('D501','D602','D603','D604','D605')}}

if __name__ == '__main__':
    enclosure.OUT = OUT / 'core-check'
    enclosure.OUT.mkdir(parents=True, exist_ok=True)
    enclosure.PLACEHOLDERS = OUT / 'boxes.json'
    with (ROOT / 'out/fab/rev-e/maratus-core-cpl.csv').open() as f:
        coords = {r['Designator']: (float(r['Mid X']), -float(r['Mid Y']), float(r['Rotation']))
                  for r in csv.DictReader(f)}
    enclosure.PLACEHOLDERS.write_text(json.dumps({r: (*coords[r], *dims) for r,dims in BOX.items()}))
    enclosure.main()
    dock_print.ROOT = OUT
    for folder in ('dock','core'):
        target = OUT / folder
        if not target.exists():
            target.symlink_to(ROOT / 'mechanical' / folder, target_is_directory=True)
    dock_print.build('tile')

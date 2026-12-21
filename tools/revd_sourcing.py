#!/usr/bin/env python3
"""Optional online JLCPCB catalogue check. Only public manufacturer codes are sent.
Use after verify_revd.py. No order or quantity is implied by schema.org availability.
"""
import csv
from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'reports/rev-e'


def lookup(code, mpn, brand):
    route = re.sub('[^a-zA-Z0-9]', '',brand) + '-' + re.sub('[^a-zA-Z0-9-]', '',mpn)
    url = f'https://jlcpcb.com/partdetail/{route}/{code}'
    status = 'unknown'
    try:
        with urlopen(url,timeout=14) as response:
            text = response.read().decode('utf-8')
        canonical = re.search(r'<link rel="canonical" href="(https://jlcpcb.com/partdetail/[^"]+)"', text)
        if canonical and canonical[1].endswith('/'+code):
            url = html.unescape(canonical[1])
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            d = json.loads(block)
            if d.get('@type') != 'Product':
                continue
            if d.get('sku')!=code or d.get('mpn')!=mpn:
                status = 'verify MPN '+str(d.get('mpn'))
            else:
                status = d.get('offers',{}).get('availability','unknown').rsplit('/',1)[-1]
            break
    except (OSError,ValueError) as exc:
        print(code, exc)
    return datetime.now(timezone.utc).date(),code,mpn,status,'unknown',url


if __name__ == '__main__':
    with (ROOT/'hardware/inputs/jlcpcb-parts.csv').open() as f:
        brands = {r['JLCPCB part']:r['Manufacturer'] for r in csv.DictReader(f)}
    with (HERE/'assembly.csv').open() as f:
        unique = {(r['LCSC'], r['MPN']) for r in csv.DictReader(f) if r['fit']!='DNP' and r['LCSC']}
    with (HERE/'sourcing.csv').open('w') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['UTC date','JLC','MPN','JLC page status','quantity','source'])
        for code,mpn in sorted(unique):
            out.writerow(lookup(code,mpn,brands[code]))
            f.flush()
            time.sleep(.75)

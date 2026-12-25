#!/usr/bin/env python3
"""Independent, read-only checks of Rev E KiCad sources. Requires KiCad 10 CLI and pcbnew."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / 'hardware'
OUT = ROOT / 'out' / 'revd' / 'verify'
FAB = ROOT / 'out' / 'fab' / 'rev-e'
REPORT = ROOT / 'reports' / 'rev-e'
BOARDS = {'core': (8, 1.2), 'dock-base': (4, 1.6), 'dock-contact': (2, 1.6)}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def cli(*args):
    subprocess.run(['kicad-cli', *args], stdout=subprocess.DEVNULL, check=True)


def short(name):
    return '-' if name.startswith('unconnected-') else name.split('/')[-1]


def compare_geometry(board, b, fps):
    """Check the actual KiCad copper against *all* route records and placements, including vias."""
    from revd_board import LAYOUT, rows
    planned = Counter()
    actual = Counter()
    for net, layer, *fields in rows(LAYOUT / f'{board}.routes'):
        planned[net, layer, *(round(float(n)*1e6) for n in fields)] += 1
    for t in b.GetTracks():
        if isinstance(t, k.PCB_VIA):
            item = (t.GetNetname(), 'via', t.GetWidth(k.F_Cu), *t.GetPosition(), t.GetDrillValue())
        else:
            require(t.GetClass() == 'PCB_TRACK', t.GetClass())
            item = (t.GetNetname(), b.GetLayerName(t.GetLayer()), t.GetWidth(), *t.GetStart(), *t.GetEnd())
        actual[item] += 1
    require(planned == actual, (board, 'route mismatch', list((planned-actual).keys())[:2],
                                list((actual-planned).keys())[:2]))
    refs = set()
    for ref, x, y, deg, side, _ in rows(LAYOUT / f'{board}.place'):
        require(ref not in refs, ref)
        refs.add(ref)
        f = fps[ref]
        angle = float(deg) if side == 'F' else 180-float(deg)
        require((side == 'B') == f.IsFlipped() and (f.GetOrientationDegrees()-angle) % 360 == 0 and
                tuple(f.GetPosition()) == tuple(round(float(v)*1e6) for v in (x,y)), (board, ref, 'placement'))
    require(refs == {r for r,f in fps.items() if not f.IsBoardOnly()}, (board, 'footprint set'))
    print(board, 'placement and track/via records', len(refs), sum(actual.values()))
    if board != 'dock-contact':
        fp = fps['J1']
        for name in ('A1','A12','B1','B12'):
            pad = fp.FindPadByNumber(name)
            require(tuple(pad.GetSize()) == (600000,1150000) and pad.GetRoundRectCornerRadius() == 240000,
                    (board, 'USB outer land', name))
        require(sum(p.GetDrillSize().x == 650000 and not p.GetNumber() for p in fp.Pads()) == 2,
                (board, 'USB locator holes'))
    if board == 'dock-base':
        # TI DSG0008A. Two .9 x .7 mm apertures, aligned with a .9 x 1.6 mm ground pad.
        f = fps['U6']
        require(f.GetOrientationDegrees()==90 and not f.IsFlipped(), 'DSG orientation')
        for n, y in enumerate([.95]*4 + [-.95]*4 + [0.], 1):
            x = [-.75,-.25,.25,.75,.75,.25,-.25,-.75,0][n-1]
            pad = f.FindPadByNumber(str(n))
            require(tuple(k.ToMM(pad.GetPosition()-f.GetPosition())) == (x,y), ('DSG location',n))
            require(tuple(k.ToMM(pad.GetSize())) == ((.9,1.6) if n==9 else (.5,.25)), ('DSG size',n))
            require(pad.IsOnLayer(k.F_Paste) == (n!=9), ('DSG stencil',n))
        windows = [(tuple(k.ToMM(p.GetPosition()-f.GetPosition())), tuple(k.ToMM(p.GetSize())))
                   for p in f.Pads() if not p.GetNumber() and p.IsOnLayer(k.F_Paste)]
        require(sorted(windows)==[((-.45,0),(.9,.7)),((.45,0),(.9,.7))], 'DSG exposed pad paste')
        # Direct transcription of TI RWB0012A land pattern, mm, unrotated.
        fp = fps['U1']
        require(fp.GetOrientationDegrees() == 90 and not fp.IsFlipped(), 'RWB top view')
        centres = [(-.65,-.2),(-.65,.2),(-.6,.75),(-.2,.75),(.2,.75),(.6,.75),
                   (.65,.2),(.65,-.2),(.6,-.75),(.2,-.75),(-.2,-.75),(-.6,-.75)]
        for n, (x,y) in enumerate(centres, 1):
            pad = fp.FindPadByNumber(str(n))
            wx,wy = tuple(k.ToMM(pad.GetPosition() - fp.GetPosition()))
            require(max(abs(wx-y),abs(wy+x)) < 2e-6, ('RWB pad centre',n))
            dims = (700000,200000) if n in (1,2,7,8) else (200000,500000)
            require(tuple(pad.GetSize()) == dims, ('RWB pad size',n))
    if board == 'core':
        # Check copper at each power pin independently of the historical project exceptions.
        for n in [9,21,26,51,54,62,75,76,77,85,91,96,101,102]:
            p = fps['U1'].FindPadByNumber(str(n))
            widths = [t.GetWidth() for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK'
                      and t.GetLayer() == k.F_Cu and t.GetNetname() == p.GetNetname()
                      and (p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()))]
            require(widths and max(widths) >= 254000, ('U1 supply escape below 10 mil',n))
            target = 508000 if n in (26,54,75,76,77,91) else 254000
            if min(widths) < target:
                print(f'  REVIEW U1.{n} {p.GetNetname()} pin neck mm', *[v/1e6 for v in widths],
                      'vs HDG supply width mm', target/1e6, 'pad width mm', min(k.ToMM(p.GetSize())))


def compare(board, spec):
    root = HW / board / ('maratus-' + board)
    sch, pcb = root.with_suffix('.kicad_sch'), root.with_suffix('.kicad_pcb')
    project = json.loads(root.with_suffix('.kicad_pro').read_text())
    require(not project['board']['design_settings']['drc_exclusions'], 'DRC exclusions')
    for kind, command, src in [('erc', ['sch', 'erc'], sch),
                               ('drc', ['pcb', 'drc', '--refill-zones', '--all-track-errors',
                                        '--schematic-parity'], pcb)]:
        file = OUT / f'{board}-{kind}.json'
        cli(*command, '--severity-all', '--format', 'json', '-o', file, src)
        data = json.loads(file.read_text())
        violations = ([v for sheet in data['sheets'] for v in sheet['violations']] if kind == 'erc'
                      else data['violations'] + data['unconnected_items'] + data['schematic_parity'])
        require(not violations, (file, violations[:3]))
        print(board, kind, '0 findings, skipped categories:',
              ', '.join(i['key'] for i in data.get('ignored_checks', [])) or 'none reported')
    xml = OUT / f'{board}.xml'
    cli('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', xml, sch)
    nodes = {}
    for net in ET.parse(xml).iter('net'):
        for node in net.iter('node'):
            key = node.get('ref'), node.get('pin')
            require(key not in nodes, key)
            nodes[key] = net.get('name')
    b = k.LoadBoard(str(pcb))
    require((b.GetCopperLayerCount(), k.ToMM(b.GetDesignSettings().GetBoardThickness())) == spec, spec)
    fp = {f.GetReference(): f for f in b.GetFootprints()}
    compare_geometry(board, b, fp)
    pads = {}
    for ref, f in fp.items():
        for pad in f.Pads():
            if not pad.GetNumber():
                continue
            key = ref, pad.GetNumber()
            net = pad.GetNetname().replace('{slash}', '/')
            require(nodes.get(key) == net, (board, key, net, nodes.get(key)))
            pads[key] = pad
    require(pads.keys() == nodes.keys(), nodes.keys() ^ pads.keys())
    nets = {key: short(name) for key, name in nodes.items()}
    nc = [name for name in nodes.values() if short(name) == '-']
    require(len(nc) == len(set(nc)), 'joined NC pins')
    table = [r for r in read(HW / 'inputs/rev-d-pin-functions.csv') if r['board'] == board]
    expected = {(r['reference'], r['pin']): r['net'] for r in table}
    refs = {r['reference'] for r in table}
    require(len(expected) == len(table) and {p for p in pads if p[0] in refs} == expected.keys(),
            (board, 'missing/duplicate pin function'))
    for key, name in expected.items():
        require(nets.get(key) == name, (board, key, name, nets.get(key)))
    print(board, *spec, 'layers/mm, schematic pins = PCB pins:', len(nodes),
          'pin functions:', len(expected), 'isolated NC:', len(nc))
    tracks = set()
    paths = defaultdict(float)
    vias = []
    for t in b.GetTracks():
        if isinstance(t, k.PCB_VIA):
            vias.append(t)
        else:
            key = (t.GetLayer(), t.GetNetname(), *sorted((tuple(t.GetStart()), tuple(t.GetEnd()))))
            require(key not in tracks, ("duplicate track", key))
            tracks.add(key)
            paths[short(t.GetNetname())] += k.ToMM(t.GetLength())
    # Multiple physical copper lands can share a single pin number, e.g. U1.105.
    smd = [p for p in b.GetPads() if p.GetNumber() and p.GetAttribute()==k.PAD_ATTRIB_SMD
           and (p.IsOnLayer(k.F_Cu) or p.IsOnLayer(k.B_Cu))]
    # Via centre inside a land. Edge encroachment needs the fabricator's DFM.
    on_pad = sum(any(p.HitTest(v.GetPosition()) for p in smd) for v in vias)
    print(board, len(vias), 'vias,', on_pad, 'centres in SMD lands')
    for start in ['DSI_D0_', 'DSI_D1_', 'DSI_CLK_', 'ETH_TX_', 'ETH_RX_', 'ACC_USB_D']:
        if start + 'P' in paths:
            pair = [paths[start + s] for s in 'PN']
            print(board, start, 'copper mm P/N', *(round(a, 4) for a in pair))
            # 10BASE-T/100BASE-TX: 1 mm is 6 ps, against 8 ns per bit. The pin rows of the Dock's connectors cost up to 0.9 mm.
            loose = start.startswith('ETH_') and board != 'dock-base'
            # ACC_USB_D: the 50 mil of check_layout.py's rule U2.
            limit = 1.27 if start == 'ACC_USB_D' else 1. if loose else .01
            require(abs(pair[0] - pair[1]) < limit, (board, start, pair))
    if board == 'core':
        rmii = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK'
                and short(t.GetNetname()).startswith('RMII_')]
        require({short(t.GetNetname()) for t in rmii} ==
                {'RMII_'+n for n in ('CRS_DV','REF_CLK','TXD0','TXD1','TX_EN','RXD0','RXD1')}, 'RMII incomplete')
        require(all(t.GetLayer() in (k.F_Cu, k.B_Cu) and t.GetWidth()==152000 for t in rmii),
                'RMII outside nominal section required')
        print(f'RMII 7 nets, {k.ToMM(sum(t.GetLength() for t in rmii)):.2f} mm routed at 0.152 mm on F/B')
        usb = [sum(paths[g+end] for g in ('USBC_D','USBC_CONN_D','USB_LINK_D')) for end in 'PN']
        require(abs(usb[0]-usb[1])<1.27, ('service USB including branches',usb))
        for group in [('USBC_D', 'USBC_CONN_D', 'USB_LINK_D'), ('SDIO_',)]:
            for end in (('P','N') if len(group) > 1 else ('CLK','CMD','D0','D1','D2','D3')):
                keys = [g + end for g in group]
                if len(group) == 1:
                    keys.append('SDIO_' + end + '_C5')
                print(board, '+'.join(keys), 'total track mm incl branches',
                      round(sum(paths[x] for x in keys), 4))
    return b, fp, pads, nets


def passive(results, ref, value, a, b, dnp=False):
    _, fp, _, nets = results
    part = fp[ref]
    got = part.GetValue(), nets[ref,'1'], nets[ref,'2'], part.IsDNP()
    require(got == (value, a, b, dnp), (ref, got))


def interfaces(core, base, contact):
    for i in range(1, 9):
        require(base[3]['J3',str(i)] == contact[3]['J1',str(i)], ('harness', i))
    require(core[1]['P1'].IsFlipped() and contact[1]['J1'].IsFlipped() and not contact[1]['P1'].IsFlipped(), 'wrong mating sides')
    offsets = set()
    for letter in 'ab':
        for i in range(1, 13):
            key = 'P1', letter + str(i)
            a, b = core[2][key].GetPosition(), contact[2][key].GetPosition()
            offsets.add((a.x - b.x, a.y - b.y))
            src = contact[3][key]
            if src != '-':
                dst = {'PATH_A':'VIN', 'PATH_B':'VIN', 'DOCK_ID':'ACC_ID', 'LIGHT_DATA':'GPIO22_PAD'}.get(src, src)
                require(core[3][key] == dst, (key, src, dst))
    require(len(offsets) == 1, ('pin header against socket', offsets))
    passive(contact, 'R101', '1k', 'DOCK_ID', 'GND')
    for row in [('R102','470R','LIGHT_5V','LIGHT_DOUT'), ('R103','100k','LIGHT_DATA','GND'), ('C101','100nF','3V3','GND'),
                ('C102','100nF','V_ACC','GND'), ('C103','10uF 10V','V_ACC','GND')]:
        passive(contact, *row)
    passive(core, 'R601', '10k 1%', '3V3', 'ACC_ID')
    for i, line in enumerate(['CLK','CMD','D0','D1','D2','D3']):
        n = 'SDIO_' + line
        passive(core, f'R{302+i}', '0R', n, n+'_C5')
        if i:
            passive(core, f'R{307+i}', '51k 1%', '3V3', n+'_C5')
    passive(core, 'R318', '51k 1%', 'SDIO_CLK_C5', '3V3')
    for i, signal in enumerate(['C5_STRAP_GPIO25', 'C5_STRAP_MTDI']):
        passive(core, f'R{313+2*i}', '10k', '3V3', signal, i == 1)
        passive(core, f'R{314+2*i}', '10k', signal, 'GND', i == 0)
    for i, n in enumerate(['VBUS','VIN']):
        passive(core, f'R{101+i}', '5.1k', 'USBC_CC'+str(i+1), 'GND')
        passive(core, f'R{113-2*i}', '22.6k 0.1%', n, 'MUX_OV'+str(2-i))
        passive(core, f'R{114-2*i}', '4.99k 0.1%', 'MUX_OV'+str(2-i), 'GND')
        passive(base, f'R{107+i}', '19.1k 1%', 'LIMIT_'+'AB'[i], 'GND')
        passive(core, f'R{216+i}', '4.02k 1%', ['DSI_REXT','CSI_REXT'][i], 'GND')
    for row in [
        ('R115','44.2k 1%','MUX_ILM','GND'), ('R119','31.6k 0.1%','3V3','BUCK3V3_FB'),
        ('R120','10.1k 0.1%','BUCK3V3_FB','GND'), ('R409','5.62R 1%','LED_K','GND'),
        ('R506','0R','PHY_CLKO','RMII_REF_CLK'), ('R508','0R','ETH_REFCLK_ALT','RMII_REF_CLK',True),
        ('R513','10k','ETH_PHY_RST_N','GND'), ('R707','10k','3V3','USB_ISOLATE'),
        ('R708','31.6k 0.1%','VBUS','VBUS_DIV'), ('R709','3.92k 0.1%','VBUS_DIV','GND'),
        ('C301','10uF 10V','3V3','GND'), ('C302','100nF','3V3','GND'),
        ('C118','1uF','VIN','GND'), ('C104','22uF 25V','5V_SYS','GND'),
        ('C105','22uF 25V','5V_SYS','GND'), ('C108','22uF 25V','5V_SYS','GND')]:
        passive(core, *row)
    for i in range(306,309):
        passive(core, f'C{i}', '22uF 25V', '3V3', 'GND')
    for ref in ('C309','C310'):
        passive(core,ref,'100nF','3V3','GND')
    for ref in ('C220','C232'):
        passive(core,ref,'100nF','PHY_3V3','GND')
    for ref,net in [('R214','RMII_TXD1'),('R215','TP_GPIO36')]:
        passive(core,ref,'10k','PHY_3V3',net)
    for part,n in [('U1',62), ('U1',96), ('U7',13), ('U7',31), ('U17',5)]:
        require(core[3][part,str(n)]=='PHY_3V3', ('RMII voltage domain',part,n))
    print('Shared RMII supply verified at P4 IO4/6, IP101GRI VDDIO/AVDD and strap resistors')
    for i, val in enumerate(['100nF','10uF 6.3V']*2,501):
        passive(core, f'C{i}', val, 'PHY_3V3', 'GND')
    for i, name in enumerate(['COL','CRS','RXER','AD0'],514):
        passive(core, f'R{i}', '5.1k', 'PHY_3V3', 'PHY_'+name)
    passive(core, 'R512', '1.5k', 'PHY_3V3', 'ETH_MDIO')
    passive(core, 'C509', '4.7uF 10V', '5V_SYS', 'GND')
    passive(core, 'C510', '22uF 25V', 'PHY_3V3', 'GND')
    require(core[1]['U17'].GetValue() == 'TPS7A2033PDBVR' and not core[1]['U17'].IsDNP(), 'U17')
    for ref in ('U10', 'U16'):
        require(core[1][ref].GetValue() == 'TLV803EA29DBZR' and not core[1][ref].IsDNP(), ref)
    for row in [
        ('R104', '499k 1%', 'VIN', 'DET_A'), ('R109', '200k 1%', 'DET_A', 'DET_B'),
        ('R110', '200k 1%', 'DET_B', 'VBUS_DET'),
        ('R113','10k','VIN','FUSE_EN'), ('R114','10k','FUSE_EN','GND'), ('R115','1.54k 1%','FUSE_ILM','GND'),
        ('R116','10k','CC_3V3','CC_OUT1'), ('R117','10k','CC_3V3','CC_OUT2'),
        ('R118','100k','CC_3A','GND'), ('R119','1.5k 1%','FUSE_ILM','ILM_BOOST'),
        ('C116','100nF','CC_3V3','GND'),
        ('C114','100nF','VIN','GND'), ('C115','100nF','VSAFE','GND'), ('C106','1uF 25V','VSAFE','GND'),
        ('C109','100nF','VSAFE','GND'), ('C111','100nF','VSAFE','GND'),
        ('C107', '4.7uF 10V', 'CC_3V3', 'GND')]:
        passive(base, *row)
    for ref, mpn in [('U1','TUSB320LAIRWBR'), ('U2','TPS2553DBVR'), ('U3','TPS2553DBVR'),
                     ('U5','TPS70933DBVR'), ('U6','TPS259531DSGR'), 
                     ('U7','SN74LVC1G02DBVR'), ('Q3','AO3400A')]:
        require(base[1][ref].GetValue() == mpn and not base[1][ref].IsDNP(), ref)
    windows = [(tuple(k.ToMM(p.GetPosition())), tuple(k.ToMM(p.GetSize())))
               for p in core[1]['J2'].Pads() if not p.GetNumber() and p.IsOnLayer(k.F_Paste)]
    require(sorted(windows) == [((round(32.56 + .5*i, 2), 50.105), (.25,.65)) for i in range(20)],
            ('J2 paste', windows[:1]))
    print('Harness 8/8, header pins over the Core socket 24/24, J2 stencil 20/20, critical passives checked')


def assembly(all_results):
    parts = {(r['Value'], r['Footprint']): r for r in read(HW / 'inputs/jlcpcb-parts.csv')}
    manual = []
    for board, (_, fps, _, _) in all_results.items():
        prefix = f'maratus-{board}-'
        with zipfile.ZipFile(FAB / (prefix + 'gerber.zip')) as z:
            copper = [f for f in z.namelist() if '_Cu.' in f]
            require(z.testzip() is None and len(copper) == BOARDS[board][0], copper)
        bom = {r: row['LCSC Part #'] for row in read(FAB / (prefix + 'bom.csv'))
               for r in row['Designator'].split(',')}
        pos = read(FAB / (prefix + 'cpl.csv'))
        require(Counter(r['Designator'] for r in pos) == Counter(bom.keys()), board)
        expected = {}
        count = Counter()
        for ref, f in sorted(fps.items()):
            footprint = f.GetFPIDAsString()
            if footprint.startswith(('TestPoint:', 'MountingHole:', 'Symbol:')) or ref.startswith('LOGO'):
                continue
            part = parts.get((f.GetValue(), footprint))
            require(part or f.IsDNP(), (board, ref, f.GetValue(), footprint))
            code = (part or {}).get('JLCPCB part', '')
            how = 'DNP' if f.IsDNP() else 'manual' if (f.IsFlipped() and board == "core") or not code else 'SMT'
            if how == 'SMT':
                expected[ref] = code
            count[how] += 1
            manual.append([board, ref, how, 'back' if f.IsFlipped() else 'front',
                           f.GetValue(), (part or {}).get('MPN', ''), code, footprint])
        require(expected == bom, (board, expected.items() ^ bom.items()))
        if board == 'dock-base':
            bottom = set('C101 C103 C104 C105 C107 C116 D1 Q3 R103 R116 R117 R118 R119 U7'.split())
            require({r['Designator'] for r in pos if r['Layer']=='bottom'} == bottom, 'dock back population')
            for row in pos:
                f = fps[row['Designator']]
                x,y = k.ToMM(f.GetPosition())
                require(row['Layer'] == ('bottom' if f.IsFlipped() else 'top') and
                        abs(float(row['Mid X'])-x)<1e-6 and abs(float(row['Mid Y'])+y)<1e-6 and
                        (float(row['Rotation'])-f.GetOrientationDegrees())%360==0, row)
            print('Dock base both sides, including 14 back placements. Coordinates and angles match KiCad.')
        if board == 'dock-contact':
            require({(r['Designator'], r['Layer']) for r in pos} == {(r, 'bottom') for r in 'C101 C102 C103 J2 R101 R102 R103 U1'.split()},
                    'contact back population')
            print('Contact board: eight placements, all on the back.')
        if board == 'core':
            j2 = next(r for r in pos if r['Designator'] == 'J2')
            require([float(j2[x]) for x in ('Mid X','Mid Y','Rotation')] == [37.31,-48.915,180], j2)
        print(board, len(copper), 'Gerber copper layers, BOM=CPL', dict(count))
    with (REPORT / 'assembly.csv').open('w') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['board','ref','fit','side','value','MPN','LCSC','footprint'])
        w.writerows(manual)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True, parents=True)
    REPORT.mkdir(exist_ok=True, parents=True)
    print('KiCad', subprocess.check_output(['kicad-cli','version'], text=True).strip())
    results = {name: compare(name, spec) for name, spec in BOARDS.items()}
    interfaces(*results.values())
    subprocess.run([sys.executable, ROOT / 'tools/jlc.py'], check=True, stdout=subprocess.DEVNULL)
    assembly(results)
    print('Digital checks complete. No electrical or manufacturing sign-off.')

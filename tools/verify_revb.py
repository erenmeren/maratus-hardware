#!/usr/bin/env python3
"""Independent, read-only checks of Rev B KiCad sources. Requires KiCad 10 CLI and pcbnew."""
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
OUT = ROOT / 'out' / 'revb' / 'verify'
FAB = ROOT / 'out' / 'fab' / 'rev-b'
REPORT = ROOT / 'reports' / 'rev-b'
BOARDS = {'core': (8, 1.2), 'dock-base': (4, 1.6), 'dock-contact': (2, 1.2)}
MECHANICAL = {('BZ701', '3'), ('BZ701', '4')}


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
    pads = {}
    for ref, f in fp.items():
        for pad in f.Pads():
            if not pad.GetNumber():
                continue
            key = ref, pad.GetNumber()
            net = pad.GetNetname().replace('{slash}', '/')
            if board == 'core' and key in MECHANICAL:
                require(not net, key)
                continue
            require(nodes.get(key) == net, (board, key, net, nodes.get(key)))
            pads[key] = pad
    require(pads.keys() == nodes.keys(), nodes.keys() ^ pads.keys())
    nets = {key: short(name) for key, name in nodes.items()}
    nc = [name for name in nodes.values() if short(name) == '-']
    require(len(nc) == len(set(nc)), 'joined NC pins')
    table = [r for r in read(HW / 'inputs/rev-b-pin-functions.csv') if r['board'] == board]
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
    smd = [p for p in pads.values() if p.GetAttribute() == k.PAD_ATTRIB_SMD]
    # Via centre inside a land. Edge encroachment needs the fabricator's DFM.
    on_pad = sum(any(p.HitTest(v.GetPosition()) for p in smd) for v in vias)
    print(board, len(vias), 'vias,', on_pad, 'centres in SMD lands')
    for start in ['DSI_D0_', 'DSI_D1_', 'DSI_CLK_', 'ETH_TX_', 'ETH_RX_', 'ACC_USB_D']:
        if start + 'P' in paths:
            pair = [paths[start + s] for s in 'PN']
            print(board, start, 'copper mm P/N', *(round(a, 4) for a in pair))
            require(abs(pair[0] - pair[1]) < .01, (board, start, pair))
    if board == 'core':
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
    require(core[1]['P1'].IsFlipped() and contact[1]['J1'].IsFlipped(), 'wrong mating sides')
    for row, letter in enumerate('ab', 1):
        for i in range(1, 11):
            pin = letter + str(i)
            ref = 'P' + str(100 * row + i)
            target, spring = core[2]['P1',pin], contact[2][ref,'1']
            offset = tuple(k.ToMM(target.GetPosition() - spring.GetPosition()))
            require(offset == (18., 57.) and not contact[1][ref].IsFlipped(), (ref, offset))
            src = contact[3][ref,'1']
            require(contact[1][ref].IsDNP() == (src == '-'), ref)
            if src != '-':
                dst = {'PATH_A':'VIN', 'PATH_B':'VIN', 'DOCK_ID':'ACC_ID'}.get(src, src)
                require(core[3]['P1',pin] == dst, (pin, src, dst))
    passive(contact, 'R101', '1k', 'DOCK_ID', 'GND')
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
        passive(base, f'R{107+i}', '20k 1%', 'LIMIT_'+'AB'[i], 'GND')
        passive(core, f'R{216+i}', '4.02k 1%', ['DSI_REXT','CSI_REXT'][i], 'GND')
    for row in [
        ('R115','44.2k 1%','MUX_ILM','GND'), ('R119','31.6k 0.1%','3V3','BUCK3V3_FB'),
        ('R120','10.1k 0.1%','BUCK3V3_FB','GND'), ('R409','5.1R 1%','LED_K','GND'),
        ('R506','0R','PHY_CLKO','RMII_REF_CLK'), ('R508','0R','ETH_REFCLK_ALT','RMII_REF_CLK',True),
        ('R513','10k','ETH_PHY_RST_N','GND'), ('R707','10k','3V3','USB_ISOLATE'),
        ('R708','31.6k 0.1%','VBUS','VBUS_DIV'), ('R709','3.40k 0.1%','VBUS_DIV','GND'),
        ('C301','10uF 10V','3V3','GND'), ('C302','100nF','3V3','GND'),
        ('C118','1uF','VIN','GND'), ('C104','22uF 25V','5V_SYS','GND'),
        ('C105','22uF 25V','5V_SYS','GND'), ('C108','22uF 25V','5V_SYS','GND')]:
        passive(core, *row)
    windows = [(tuple(k.ToMM(p.GetPosition())), tuple(k.ToMM(p.GetSize())))
               for p in core[1]['J2'].Pads() if not p.GetNumber() and p.IsOnLayer(k.F_Paste)]
    require(sorted(windows) == [((round(32.56 + .5*i, 2), 50.105), (.25,.65)) for i in range(20)],
            ('J2 paste', windows[:1]))
    print('Harness 8/8, contact XY 20/20, springs 14 fitted, J2 stencil 20/20, critical passives checked')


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
            how = 'DNP' if f.IsDNP() else 'manual' if f.IsFlipped() or not code else 'SMT'
            if how == 'SMT':
                expected[ref] = code
            count[how] += 1
            manual.append([board, ref, how, 'back' if f.IsFlipped() else 'front',
                           f.GetValue(), (part or {}).get('MPN', ''), code, footprint])
        require(expected == bom, (board, expected.items() ^ bom.items()))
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

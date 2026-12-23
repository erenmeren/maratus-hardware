"""Optional comparison to the parent design, requires Core E2 in the local Git history."""
from collections import Counter
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from reve_checks import ROOT, board, k, require

BASE = '71c69bbeebcc78320499dabb363b20dd2e34e64f'
MOVED = {'LOGO1', 'SW701', 'D703', 'D101', 'J1', 'H2'}       # the key 3.7 mm further in, symmetric holes, USB-C level with the body
GONE = {'H5', 'BZ701', 'C701', 'D702', 'Q701', 'R703', 'R704', 'R705'}     # a screw hole, the buzzer with its driver
ADDED = {'U19', 'C708', 'C709', 'LS701'}            # amplifier and speaker
REWIRED = {('U1', '5'), ('U1', '6'), ('U1', '7'), ('U1', '8')}
NETS = {'GND', 'VBUS', '5V_SYS', '/AUDIO_DIN', '/AUDIO_SD_N', '/AUDIO_LRCLK', '/AUDIO_BCLK', '/misc/SPK_P', '/misc/SPK_N',
        '/BUZZER_PWM', '/misc/BUZZER_P', '/misc/BUZZER_N', '/misc/BUZZER_GATE', '/SERVICE_BTN_N', '/C5_BOOT', '/C5_U0TXD', '/C5_U0RXD', '/ETH_MDIO', '/ETH_PHY_RST_N',
        '/USBC_CONN_DP', '/USBC_CONN_DN', '/power/USBC_CC1', '/power/USBC_CC2'}


def footprints(b):
    return {f.GetReference(): (f.GetValue(), f.GetFPIDAsString(), f.GetOrientationDegrees(),
                               tuple(f.GetPosition()), f.IsFlipped(), f.IsDNP())
            for f in b.GetFootprints()}


def pinmap(b):
    return Counter((f.GetReference(), p.GetNumber(), p.GetNetname())
                   for f in b.GetFootprints() for p in f.Pads())


def tracks(b):
    return Counter((t.GetNetname(), b.GetLayerName(t.GetLayer()), tuple(t.GetStart()), tuple(t.GetEnd()),
                    t.GetWidth(k.F_Cu) if isinstance(t, k.PCB_VIA) else t.GetWidth(),
                    t.GetDrillValue() if isinstance(t, k.PCB_VIA) else 0) for t in b.GetTracks())


def parent(name):
    return subprocess.check_output(['git', 'show', f'{BASE}:hardware/{name}/maratus-{name}.kicad_pcb'], cwd=ROOT)


def core():
    with TemporaryDirectory() as path:
        before = Path(path) / 'maratus-core.kicad_pcb'
        before.write_bytes(parent('core'))
        old, new = k.LoadBoard(str(before)), board('core')
    a, b = footprints(old), footprints(new)
    require({r for r in a.keys() | b.keys() if a.get(r) != b.get(r)} == MOVED | GONE | ADDED, 'footprints')
    require(not GONE & b.keys() and not ADDED & a.keys(), 'parts')
    for r in MOVED:
        require(a[r][:2] == b[r][:2] and a[r][4:] == b[r][4:], r)      # only place and angle differ
    kept = lambda b: Counter({q: n for q, n in pinmap(b).items() if q[0] not in GONE | ADDED and q[:2] not in REWIRED})
    require(kept(old) == kept(new), 'pad nets')
    gone, drawn = tracks(old) - tracks(new), tracks(new) - tracks(old)
    require({t[0] for t in gone + drawn} == NETS, {t[0] for t in gone + drawn})
    print('PASS core. Other E2 parts and pad nets unchanged. Moved', *sorted(MOVED), '. Outline without tabs')
    print('  Removed', *sorted(GONE), '. Added', *sorted(ADDED), '. GPIO5 to 8 carry the audio lines')
    print('  Tracks and vias removed', gone.total(), 'and new', drawn.total(), 'on', *sorted(NETS))


if __name__ == '__main__':
    print('Core E2 baseline', BASE, 'compared with saved PCB files. Zone fills and graphics excluded.')
    core()
    for name in ('dock-base', 'dock-contact'):
        require(parent(name) == (ROOT / f'hardware/{name}/maratus-{name}.kicad_pcb').read_bytes(), name)
        print(f'PASS {name}. The board file equals E2 byte for byte.')

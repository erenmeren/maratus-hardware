#!/usr/bin/env python3
"""Trial harness for one group of critical routes: draw it on a stripped board, DRC, picture.

  python3 tools/groupdev.py GROUP.py OUTDIR [--view x0,y0,x1,y1] [--with OTHER.py ...]

GROUP.py is a module like those in tools/crit, with
    PLACE   = {ref: (x, y, rotation)}      parts of this group, placed by hand (mm, degrees as tools/pcb.py FIXED)
    ZONES   = [(layer, net, (x0, y0, x1, y1))]   copper areas of this group, e.g. (critical.SUPPLY, "GND", box) under a
                                           B.Cu track, or ("F.Cu", "VDD_HP", box) for supply copper
    NO_B    = [(x0, y0, x1, y1)]           B.Cu rectangles the autorouter must keep free (no track, no via)
    def build(pad) -> route.Plan           pad(ref, number) -> (x, y) of the pad centre

The harness takes the placed board out/pcb/placed.kicad_pcb, removes every track, via and automatically placed
part, keeps the fixed parts (tools/pcb.py FIXED and every group of tools/critical.py), moves the PLACE parts of
GROUP.py and of every --with module to their positions, draws the groups of tools/critical.py, the --with groups
and this group, fills the zones and writes OUTDIR/board.kicad_pcb. It prints
  - the track length of each net of this group,
  - every DRC violation that involves a net or a part of this group (clearance, shorts, courtyards, holes ...),
  - with --view, the path of a PNG of that rectangle of the board (F.Cu red, In2.Cu and B.Cu in KiCad's colours, 100 px per mm).
Unconnected items are expected and not printed: most of the board's parts are not on this board.
tools/check_layout.py OUTDIR/board.kicad_pcb then measures the rules. A group that is already in tools/critical.py
is drawn from there: to work on it, give an empty GROUP.py (PLACE, ZONES = {}, []; build returns route.Plan()).
Needs rsvg-convert and ImageMagick for --view.
"""
import collections
import importlib.util
import pathlib
import re
import subprocess
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import critical  # noqa: E402
import pcb  # noqa: E402
import route  # noqa: E402

MM = pcbnew.ToMM


def load(path):
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def strip(out, keep):
    """Stage 1, in its own process: pcbnew's Python lists are unusable once items have been removed."""
    board = pcbnew.LoadBoard(str(pcb.OUT / 'placed.kicad_pcb'))
    gone = [t for t in board.GetTracks()]
    gone += [z for z in board.Zones() if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) or z.GetZoneName().startswith('critical')]
    gone += [fp for fp in board.GetFootprints() if fp.GetReference() not in keep and not fp.GetReference().startswith(('H', 'LOGO'))]
    for item in gone:
        board.Remove(item)
    pcbnew.SaveBoard(str(out), board)


def main():
    args = sys.argv[1:]
    view = None
    if '--view' in args:
        i = args.index('--view')
        view = [float(v) for v in args[i + 1].split(',')]
        del args[i:i + 2]
    others = []
    while '--with' in args:
        i = args.index('--with')
        others.append(load(args[i + 1]))
        del args[i:i + 2]
    if args[0] == '--strip':
        return strip(pathlib.Path(args[1]), set(args[2:]))
    group, outdir = load(args[0]), pathlib.Path(args[1]).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / 'board.kicad_pcb'
    place = dict(critical.PLACE)
    for mod in others + [group]:
        place.update(mod.PLACE)
    keep = set(pcb.FIXED) | set(place)
    subprocess.run([sys.executable, __file__, '--strip', str(out), *sorted(keep)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    board = pcbnew.LoadBoard(str(out))
    for fp in board.GetFootprints():
        if fp.GetReference() in place:
            x, y, rot = place[fp.GetReference()]
            fp.SetPosition(pcb.P(x, y))
            fp.SetOrientationDegrees(rot)
    pads = {(fp.GetReference(), p.GetNumber()): (MM(p.GetPosition().x), MM(p.GetPosition().y))
            for fp in board.GetFootprints() for p in fp.Pads()}
    missing = [r for r in place if not board.FindFootprintByReference(r)]
    if missing:
        raise SystemExit(f'PLACE names parts that are not on the board: {missing}')
    pad = lambda ref, num: pads[(ref, str(num))]
    base = critical.build(pad)
    for mod in others:
        part = mod.build(pad)
        base.tracks += part.tracks
        base.vias += part.vias
    mine = group.build(pad)
    for mod in others + [group]:
        critical.ZONES.extend(mod.ZONES)
        critical.NO_B.extend(getattr(mod, 'NO_B', []))
        critical.NO_IN.extend(getattr(mod, 'NO_IN', []))
    base.apply(board)
    added = mine.apply(board)
    pcb.critical_areas(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(out), board)
    for suffix in ('.kicad_pro', '.kicad_dru'):     # after SaveBoard: it writes a project file with default rules
        (outdir / ('board' + suffix)).write_text(pcb.PCB.with_suffix(suffix).read_text())
    print(f'{added} items added ({len(mine.tracks)} tracks, {len(mine.vias)} vias) -> {out}')
    lens, vias = collections.defaultdict(float), collections.Counter(n for n, *_ in mine.vias)
    for net, layer, width, a, b in mine.segments():
        lens[net] += ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
    for net in sorted(lens):
        print(f'  {net:26s} {lens[net]:8.3f} mm {lens[net] / 0.0254:7.0f} mil  vias {vias[net]}')
    rpt = outdir / 'drc.rpt'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--severity-all', '-o', str(rpt), str(out)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    nets = {n for n, *_ in mine.tracks} | {n for n, *_ in mine.vias if n != 'GND'}
    refs = set(group.PLACE)
    shown = collections.Counter()
    for blk in re.split(r'\n(?=\[)', rpt.read_text()):
        m = re.match(r'\[(\w+)\]', blk)
        if not m or m.group(1) in ('unconnected_items', 'lib_footprint_mismatch', 'via_dangling', 'track_dangling'):
            continue
        if m.group(1) in ('pth_inside_courtyard', 'npth_inside_courtyard') and 'Footprint P1' in blk:
            continue    # the six known ones: J1's stakes in P1's courtyard
        mine_gnd = any(f'({x:.4f} mm, {y:.4f} mm)' in blk for n, x, y, *_ in mine.vias if n == 'GND')
        if any(f'[{n}]' in blk for n in nets) or any(re.search(rf'\b(of|Footprint) {r}\b', blk) for r in refs) or mine_gnd:
            shown[m.group(1)] += 1
            if shown[m.group(1)] <= 15:
                print('  DRC', ' | '.join(line.strip() for line in blk.strip().splitlines()[:4])[:340])
    print('DRC violations that involve this group:', dict(shown) or 'none', f'(full report: {rpt})')
    if view:
        x0, y0, x1, y1 = view
        svg, png = outdir / 'view.svg', outdir / 'view.png'
        subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '--mode-single', '--layers', 'F.Cu,In2.Cu,B.Cu,F.Fab,Edge.Cuts',
                        '--page-size-mode', '2', '--exclude-drawing-sheet', '-o', str(svg), str(out)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        bb = board.GetBoardEdgesBoundingBox()
        bx, by, bw = MM(bb.GetX()), MM(bb.GetY()), MM(bb.GetWidth())
        px = 100
        subprocess.run(['rsvg-convert', '-w', str(int(bw * px)), '-b', 'white', str(svg), '-o', str(outdir / 'full.png')], check=True)
        subprocess.run(['magick', str(outdir / 'full.png'), '-crop',
                        f'{int((x1 - x0) * px)}x{int((y1 - y0) * px)}+{int((x0 - bx) * px)}+{int((y0 - by) * px)}', '+repage', str(png)], check=True)
        print(f'view: {png}  ({x0}..{x1} mm wide, {y0}..{y1} mm high, 100 px per mm, origin top left = ({x0}, {y0}))')


if __name__ == '__main__':
    main()

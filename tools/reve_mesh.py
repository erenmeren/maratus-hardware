"""Validate binary print meshes, including the Dock's parts and the set of USB-C locks."""
from collections import Counter
from pathlib import Path
from struct import pack_into, unpack_from
import sys


def check(path, *, clean_key=False):
    data = bytearray(path.read_bytes())
    count, = unpack_from('<I', data, 80)
    if len(data) != 84 + 50 * count or not count:
        raise ValueError(f'{path} is not a populated binary STL')
    edges = Counter()
    changed = False
    kept = 0
    for i in range(count):
        points = []
        for j in range(3):
            start = 84 + 50*i + 12 + 12*j
            xyz = unpack_from('<3f', data, start)
            # After the 180° build-plate rotation, the same z=0 edge can
            # be written twice at different numerical zeros (~1e-15 mm).
            vertex = tuple(0. if abs(n) < 1e-9 else n for n in xyz)
            if xyz != vertex:
                pack_into('<3f', data, start, *vertex)
                changed = True
            points.append(vertex)
        # On the spherical key face OCCT can triangulate the pole with two
        # identical vertices. Drop only zero-area faces on the print copy.
        # No vertex welding, gap filling or changes to the original solid.
        if clean_key and len(set(points)) < 3:
            continue
        if kept != i:
            data[84+50*kept:134+50*kept] = data[84+50*i:134+50*i]
        kept += 1
        edges.update(zip(points, points[1:] + points[:1]))
    if not kept or any(a == b or n != 1 or edges[b, a] != 1 for (a, b), n in edges.items()):
        raise ValueError(f'{path} has an open, duplicate or incorrectly wound edge')
    if kept != count:
        del data[84+50*kept:]
        pack_into('<I', data, 80, kept)
        print(f'{path.name} omitted {count-kept} zero-area triangle(s) with repeated vertices.')
        changed = True
    if changed:
        path.write_bytes(data)
    print(f'PASS {path.name} {kept} facets, every edge has exactly one reversed mate.')


if __name__ == '__main__':
    for part in ('usb-lock', *(f'usb-lock-set/lock-{n}' for n in range(24, 32)), 'filler-lan', 'lan-plug', 'shell', 'plate', 'light-ring'):
        check(Path(sys.argv[1]) / (part + '.stl'))

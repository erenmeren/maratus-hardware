#!/usr/bin/env python3
"""Prepare prototype previews from saved Rev E boards. Run tools/verify_revd.py first.

Copper, references and stackups are checked separately. Stock, sourcing, rotation,
manual operations and the physical stencil still need approval.
"""
import math
import csv
import pathlib
import subprocess
import sys
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "fab" / "rev-e"
PARTS = ROOT / "hardware" / "inputs" / "jlcpcb-parts.csv"
BOARDS = {"maratus-core": ("core", 8, True),
          "maratus-dock-base": ("dock-base", 4, True),
          "maratus-dock-contact": ("dock-contact", 2, True)}       # folder, copper layers, assembled by JLCPCB
NOT_PARTS = ("TestPoint:", "MountingHole:")                   # pads and holes of the board itself
# Dock base uses both sides, the contact board its back only. Pin headers and the Core's back stay manual.
BY_HAND = "back-side assembly, see manual.csv"


def cli(*args):
    subprocess.run(["kicad-cli", *map(str, args)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def gerbers(name, folder, layers):
    board = ROOT / "hardware" / folder / f"{name}.kicad_pcb"
    section = board.read_text().split("(layers", 1)[1].split("(setup", 1)[0]
    if section.count('.Cu"') != layers:
        raise ValueError(f"{folder} layer count changed. Recheck the stack before export.")
    copper = ",".join(["F.Cu", *(f"In{k}.Cu" for k in range(1, layers - 1)), "B.Cu"])
    with tempfile.TemporaryDirectory() as tmp:
        cli("pcb", "export", "gerbers", "-o", tmp, "--subtract-soldermask", "-l",
            copper + ",F.Paste,B.Paste,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts", board)
        cli("pcb", "export", "drill", "-o", tmp + "/", "--excellon-separate-th", board)
        files = sorted(pathlib.Path(tmp).iterdir())
        with zipfile.ZipFile(OUT / f"{name}-gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.name)
    return len(files)


def core_stencil():
    """Additional top stencil from a temporary board. Keep the original CAM archive intact."""
    import pcbnew as k
    src = ROOT / 'hardware/core/maratus-core.kicad_pcb'
    b = k.LoadBoard(str(src))
    for f in b.GetFootprints():
        if f.IsDNP():
            for pad in f.Pads():
                layers = pad.GetLayerSet()
                layers.RemoveLayer(k.F_Paste)
                pad.SetLayerSet(layers)
    with tempfile.TemporaryDirectory() as temp:
        path = pathlib.Path(temp) / src.name
        k.SaveBoard(str(path), b)
        cli('pcb', 'export', 'gerbers', '-o', temp, '--subtract-soldermask', '-l', 'F.Paste', path)
        paste = path.with_name('maratus-core-F_Paste.gtp')
        (OUT / 'maratus-core-fitted-F_Paste.gtp').write_bytes(paste.read_bytes())


def on_back(name, folder):
    """References of the parts on the board's back."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = pathlib.Path(tmp) / "pos.csv"
        cli("pcb", "export", "pos", "-o", raw, "--format", "csv", "--units", "mm", "--side", "back", "--exclude-dnp",
            ROOT / "hardware" / folder / f"{name}.kicad_pcb")
        return {r["Ref"] for r in csv.DictReader(raw.open())}


def bom(name, folder, parts, back=frozenset()):
    """Writes the BOM of the parts JLCPCB fits. Returns their references and the lines it does not fit."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = pathlib.Path(tmp) / "bom.csv"
        cli("sch", "export", "bom", "--fields", "Reference,Value,Footprint,${DNP}", "--group-by", "Value,Footprint,${DNP}",
            "--ref-range-delimiter", "", "-o", raw, ROOT / "hardware" / folder / f"{name}.kicad_sch")
        rows = list(csv.DictReader(raw.open()))
    fitted, left, unknown, lines = set(), [], [], {}      # lines: one per part number
    for r in rows:
        refs, key = r["Reference"], (r["Value"], r["Footprint"])
        if r["DNP"] or r["Footprint"].startswith(NOT_PARTS):
            continue
        if key not in parts:
            unknown.append(f"{refs}: {key[0]} | {key[1]}")
        elif not parts[key]["JLCPCB part"]:
            left.append(f"{refs}: {key[0]}, {parts[key]['MPN']} - manual assembly, see manual.csv")
        else:
            manual = set() if folder != 'core' else back
            automated = [ref for ref in refs.split(",") if ref not in manual]
            left += [f"{ref}: {key[0]}, {parts[key]['MPN']} ({parts[key]['JLCPCB part']}) - {BY_HAND}"
                     for ref in refs.split(",") if ref in manual]
            if automated:
                line = lines.setdefault(parts[key]["JLCPCB part"], [parts[key]["MPN"], [], key[1].split(":")[-1]])
                line[1] += automated
                fitted.update(automated)
    if unknown:
        sys.exit(f"{name}: no line in {PARTS.name} for:\n  " + "\n  ".join(unknown))
    with (OUT / f"{name}-bom.csv").open("w", newline="") as f:
        csv.writer(f).writerows([("Comment", "Designator", "Footprint", "LCSC Part #"),
                                 *[(mpn, ",".join(refs), fp, part) for part, (mpn, refs, fp) in lines.items()]])
    (OUT / f"{name}-not-fitted.txt").write_text("\n".join(left) + "\n")
    return fitted, left, len(lines)


def cpl(name, folder, fitted):
    with tempfile.TemporaryDirectory() as tmp:
        raw = pathlib.Path(tmp) / "pos.csv"
        cli("pcb", "export", "pos", "-o", raw, "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp",
            ROOT / "hardware" / folder / f"{name}.kicad_pcb")
        rows = [r for r in csv.DictReader(raw.open()) if r["Ref"] in fitted]
    # The FH34SRJ library origin is at the contact row. Its F.Fab body
    # spans local y=-0.80..3.03, centre y=1.115. KiCad POS uses +Y up.
    for r in rows:
        if r["Package"].startswith("Hirose_FH34SRJ-20S-"):
            a = math.radians(float(r["Rot"]))
            r["PosX"] = f'{float(r["PosX"]) + 1.115 * math.sin(a):.6f}'
            r["PosY"] = f'{float(r["PosY"]) - 1.115 * math.cos(a):.6f}'
    missing = fitted - {r["Ref"] for r in rows}
    assert not missing, f"{name}: in the BOM but not on the board: {sorted(missing)}"
    with (OUT / f"{name}-cpl.csv").open("w", newline="") as f:
        csv.writer(f).writerows([("Designator", "Mid X", "Mid Y", "Layer", "Rotation"),
                                 *[(r["Ref"], r["PosX"], r["PosY"], r["Side"], r["Rot"]) for r in rows]])
    return {r["Side"] for r in rows}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    parts = {(r["Value"], r["Footprint"]): r for r in csv.DictReader(PARTS.open())}
    for name, (folder, layers, assembled) in BOARDS.items():
        print(f"{name}: {gerbers(name, folder, layers)} Gerber and drill files", end="")
        if folder == "core":
            core_stencil()
        if assembled:
            fitted, left, kinds = bom(name, folder, parts, on_back(name, folder))
            sides = cpl(name, folder, fitted)
            location = ' and '.join(sorted(sides)) or 'manual assembly only'
            print(f'; {len(fitted)} placements, {kinds} kinds ({location}), {len(left)} manual lines', end='')
        print()

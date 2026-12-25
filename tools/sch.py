#!/usr/bin/env python3
"""Generate the Maratus Core KiCad schematic from the descriptions in tools/sheets/.

    python3 tools/sch.py gen            # rewrite hardware/core/*.kicad_sch and the maratus symbol lib
    python3 tools/sch.py pins LIB:NAME  # pin table of a library symbol

The .kicad_sch files are generated output. Edit tools/sheets/<sheet>.py and regenerate;
edits made in the KiCad GUI are lost on the next run.

Style: parts are drawn
wired to what they belong to. In each group an IC's left and right pins are wired out to the passives on
that pin's net: pull-ups go up to a rail label, shunts down to GND, a series part sits in line with the
next net's parts after it, and a rail pin carries the group's capacitors for that rail. Passives that
belong to no IC pin form small trees rooted at a label; capacitors from a rail to GND form a bank under
the rail's label (one bank per `note`, e.g. per P4 supply pad). Every net keeps its name as a label.
Pins with nothing in the group keep a stub and a label. Rails are global labels, nets that leave a sheet
are hierarchical labels, everything else is a local label. A group title used again adds to that group.

Checks done here (the generator fails instead of writing a wrong file):
- every pin of every part is assigned a net or NC, by pin number or pin name
- pin keys that do not exist on the symbol are rejected
- a footprint must exist in a footprint library and have a pad for every symbol pin number
  (or be "" = not chosen yet)
- a local net used on one pin only is rejected (typo guard)
- every hierarchical label of a sheet is used, and every cross-sheet P4 net exists in the pin map
"""
import collections
import copy
import csv
import functools
import importlib
import math
import os
import pathlib
import re
import subprocess
import sys
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORE = ROOT / "hardware" / "core"
PROJECT = "maratus-core"
TITLE = "Maratus Core"      # tools/dock_sch.py swaps PROJECT, TITLE, REV, DATE, CORE, SHEETS and LINKS for the Dock boards
REV, DATE = "E5", "2026-12-24"
NS = uuid.UUID("6d617261-7475-732d-636f-726500000001")
KICAD_SYM = pathlib.Path(os.environ.get("KICAD10_SYMBOL_DIR", "/usr/share/kicad/symbols"))
KICAD_FP = pathlib.Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
SYM_LIBS = {"PCM_Espressif": ROOT / "hardware/lib/espressif/symbols/Espressif.kicad_sym",
            "maratus": ROOT / "hardware/lib/maratus/maratus.kicad_sym"}
FP_LIBS = {"PCM_Espressif": ROOT / "hardware/lib/espressif/footprints/Espressif.pretty",
           "maratus": ROOT / "hardware/lib/maratus/maratus.pretty"}

SHEETS = ["power", "p4-core", "wifi", "display", "ethernet", "expansion", "misc"]
RAILS = {"PHY_3V3", "3V3", "5V_SYS", "VIN", "VBUS", "V_ACC", "VDD_HP", "VDD_FLASH", "VDD_PSRAM", "VDD_MIPI"}
NC = "NC"
I, O, B = "input", "output", "bidirectional"

# Nets that cross sheets: (net, sheet A, label shape on A, sheet B, label shape on B)
LINKS = [(n, "p4-core", a, s, b) for s, rows in {
    "power": [("ACC_PWR_EN", O, I), ("ACC_PWR_FLT_N", I, O), ("PWR_SRC_ST", I, O), ("VSYS_SENSE", I, O),
              ("USBC_CC1_SENSE", I, O), ("USBC_CC2_SENSE", I, O), ("P4_EN", I, O)],
    "wifi": [("SDIO_CLK", O, I), ("SDIO_CMD", B, B), ("SDIO_D0", B, B), ("SDIO_D1", B, B), ("SDIO_D2", B, B),
             ("SDIO_D3", B, B), ("C5_EN", O, I), ("C5_BOOT", O, I), ("C5_U0RXD", O, I), ("C5_U0TXD", I, O),
             ("C5_WAKE", I, O)],
    "ethernet": [("RMII_REF_CLK", I, O), ("RMII_TX_EN", O, I), ("RMII_TXD0", O, I), ("RMII_TXD1", O, I),
                 ("RMII_CRS_DV", I, O), ("RMII_RXD0", I, O), ("RMII_RXD1", I, O), ("ETH_MDC", O, I),
                 ("ETH_MDIO", B, B), ("ETH_PHY_RST_N", O, I), ("ETH_REFCLK_ALT", O, I)],
    "display": [("DSI_CLK_P", O, I), ("DSI_CLK_N", O, I), ("DSI_D0_P", B, B), ("DSI_D0_N", B, B),
                ("DSI_D1_P", O, I), ("DSI_D1_N", O, I), ("LCD_RST_N", O, I), ("LCD_BL_PWM", O, I)],
    "misc": [("USBC_DP", B, B), ("USBC_DN", B, B), ("AUDIO_SD_N", O, I), ("AUDIO_BCLK", O, I),
             ("AUDIO_LRCLK", O, I), ("AUDIO_DIN", O, I), ("SERVICE_BTN_N", I, O)],
    "expansion": [("ACC_ID_ADC", I, O), ("ACC_IO1", B, B), ("ACC_IO2", B, B), ("ACC_INT_N", B, B),
                  ("ACC_USB_DP", B, B), ("ACC_USB_DN", B, B)]
                 + [(f"GPIO{n}", B, B) for n in (20, 21, 22, 26, 27, 32)],
}.items() for n, a, b in rows] + [
    # Not P4 pin nets, so not in the gpio map. J1 sits on `power`; its data pair goes to `misc`.
    ("USBC_CONN_DP", "power", B, "misc", B), ("USBC_CONN_DN", "power", B, "misc", B),
    # MDI pairs, names from design-spec section 7.
    ("ETH_TX_P", "ethernet", B, "expansion", B), ("ETH_TX_N", "ethernet", B, "expansion", B),
    ("ETH_RX_P", "ethernet", B, "expansion", B), ("ETH_RX_N", "ethernet", B, "expansion", B),
]

# Common footprints (KiCad standard libraries)
R0402, C0402 = "Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric"
C0603, C0805 = "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric"
TP_PAD = "TestPoint:TestPoint_Pad_D1.0mm"


# ---------- S-expressions ----------

TOKEN = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')


def parse(text):
    stack = [[]]
    for t in TOKEN.findall(text):
        if t == "(":
            stack[-1].append([])
            stack.append(stack[-1][-1])
        elif t == ")":
            stack.pop()
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(x):
    return x if isinstance(x, str) else "(" + " ".join(dump(i) for i in x) + ")"


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def uq(a):
    return re.sub(r"\\(.)", r"\1", a[1:-1]) if a.startswith('"') else a


def kids(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(key)))


def num(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


# ---------- symbol libraries ----------

@functools.lru_cache(None)
def load_lib(nick):
    path = SYM_LIBS.get(nick, KICAD_SYM / f"{nick}.kicad_sym")
    return {uq(c[1]): c for c in kids(parse(path.read_text()), "symbol")}


@functools.lru_cache(None)
def lib_symbol(lib_id):
    """Library symbol with `extends` resolved, named LIB:NAME as KiCad stores it in a schematic."""
    nick, name = lib_id.split(":", 1)
    lib = load_lib(nick)
    if name not in lib:
        raise SystemExit(f"symbol {lib_id} not found")

    def flat(n):
        sym = copy.deepcopy(lib[n])
        ext = kids(sym, "extends")
        if not ext:
            return sym
        base = flat(uq(ext[0][1]))
        bname = uq(base[1])
        props = {c[1]: c for c in kids(sym, "property")}
        out = [base[0], q(n)]
        for c in base[2:]:
            if isinstance(c, list) and c[0] == "property":
                c = props.pop(c[1], c)
            elif isinstance(c, list) and c[0] == "symbol":
                if props:  # child-only properties go before the first unit
                    out += props.values()
                    props = {}
                c[1] = q(n + uq(c[1])[len(bname):])
            out.append(c)
        return out

    sym = flat(name)
    sym[1] = q(lib_id)
    return sym


Pin = collections.namedtuple("Pin", "num name etype x y ang unit hidden")


@functools.lru_cache(None)
def pins_of(lib_id):
    name, out = lib_id.split(":", 1)[1], []
    for unit_sym in kids(lib_symbol(lib_id), "symbol"):
        unit, style = map(int, uq(unit_sym[1])[len(name) + 1:].split("_"))
        if style > 1:
            continue
        for p in kids(unit_sym, "pin"):
            at = kids(p, "at")[0]
            hidden = "hide" in p or bool(kids(p, "hide"))
            out.append(Pin(uq(kids(p, "number")[0][1]), uq(kids(p, "name")[0][1]), p[1], float(at[1]),
                           float(at[2]), int(float(at[3])) if len(at) > 3 else 0, unit, hidden))
    return out


def props_of(lib_id):
    return {uq(p[1]): p for p in kids(lib_symbol(lib_id), "property")}


@functools.lru_cache(None)
def footprint_pads(fp):
    """Pad names of a footprint, or None if the footprint does not exist."""
    lib, name = fp.split(":", 1)
    path = FP_LIBS.get(lib, KICAD_FP / f"{lib}.pretty") / f"{name}.kicad_mod"
    return set(re.findall(r'\(pad "([^"]*)"', path.read_text())) if path.exists() else None


# ---------- sheet description ----------

def interface(sheet):
    """{net: (label shape, peer sheet)} of one sheet."""
    out = {}
    for net, a, sa, b, sb in LINKS:
        if a == sheet:
            out[net] = (sa, b)
        elif b == sheet:
            out[net] = (sb, a)
    return out


FONT = "(effects (font (size 1.27 1.27)) %s)"
PAPERS = [("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]
STUB = 2.54
SIDE = {0: ("L", -1, 0, 180), 180: ("R", 1, 0, 0), 90: ("B", 0, 1, 270), 270: ("T", 0, -1, 90)}  # pin angle -> side, dx, dy, label angle
JUST = {0: "left", 90: "left", 180: "right", 270: "right"}


def est(text):
    return 1.1 * len(text) + 4


def snap(v):
    return math.ceil(v / 2.54 - 1e-9) * 2.54


class Sheet:
    def __init__(self, name):
        self.name, self.items, self.count, self.single_ok = name, [], collections.Counter(), set()
        self.used, self.retired = set(), set()
        self.base = 100 * (SHEETS.index(name) + 1)
        self.path = f"/{uid('sheet', PROJECT)}/{uid('root', 'sheet', name)}"

    # -- description API --
    def group(self, title):
        self.items.append(("group", title))

    def retire(self, *refs):
        """References of parts taken off the board: never given again (auto() skips them, part() refuses them), so
        that the parts after them keep their numbers and a board file or script never mistakes a new part for them."""
        self.retired |= set(refs)

    def auto(self, prefix):
        """Next free number of this prefix: skips retired references and those already given with ref=."""
        while True:
            self.count[prefix] += 1
            ref = f"{prefix}{self.base + self.count[prefix]}"
            if ref not in self.used and ref not in self.retired:
                return ref

    def part(self, ref, lib_id, value, pins, fp, src="", dnp=False, note=""):
        """pins: {pin number or pin name: net}. Use NC for a deliberately open pin."""
        if ref in self.used or ref in self.retired:
            raise SystemExit(f"{self.name}/{ref}: reference {'retired' if ref in self.retired else 'used twice'}")
        self.used.add(ref)
        if fp:
            pads = footprint_pads(fp)
            if pads is None:
                raise SystemExit(f"{self.name}/{ref}: footprint {fp} not found")
            missing = {p.num for p in pins_of(lib_id)} - pads
            if missing:
                raise SystemExit(f"{self.name}/{ref}: {fp} has no pad for pin(s) {sorted(missing)} of {lib_id}")
        nets, used = {}, set()
        for p in pins_of(lib_id):
            key = p.num if p.num in pins else p.name
            if key not in pins:
                raise SystemExit(f"{self.name}/{ref}: pin {p.num} ({p.name}) of {lib_id} not assigned")
            nets[p.num] = pins[key]
            used.add(key)
        if set(pins) - used:
            raise SystemExit(f"{self.name}/{ref}: {lib_id} has no pin {sorted(set(pins) - used)}")
        self.items.append(("part", dict(ref=ref, lib_id=lib_id, value=value, nets=nets, fp=fp, src=src, dnp=dnp, note=note)))
        return ref

    # ref=: a fixed reference (a part added after the sheet's numbers were set, or one that has to keep its number
    # while the parts round it change); without it the part takes the next free number of its prefix.
    def R(self, value, a, b, fp=R0402, ref=None, **kw):
        return self.part(ref or self.auto("R"), "Device:R", value, {"1": a, "2": b}, fp, **kw)

    def C(self, value, a, b="GND", fp=C0402, ref=None, **kw):
        return self.part(ref or self.auto("C"), "Device:C", value, {"1": a, "2": b}, fp, **kw)

    def tp(self, net, ref=None):
        return self.part(ref or self.auto("TP"), "Connector:TestPoint", net, {"1": net}, TP_PAD)

    def flag(self, net):
        """PWR_FLAG: tells ERC this net is powered (source is a connector or passes through a passive)."""
        return self.part(self.auto("#FLG"), "power:PWR_FLAG", "PWR_FLAG", {"1": net}, "")

    def park(self, *nets):
        """Hierarchical nets of this sheet that have no part to land on yet (connector not drawn).
        They are listed as bare labels, so ERC keeps reporting them as unconnected."""
        self.items.append(("park", nets))

    def single(self, *nets):
        """Local nets that are allowed to appear on one pin only."""
        self.single_ok |= set(nets)

    # -- rendering --
    def _instance(self, lib_id, ref, value, x, y, unit=1, rot=0, fp="", src="", dnp=False, key="", place=None):
        props = props_of(lib_id)
        s = (f'\t(symbol (lib_id {q(lib_id)}) (at {num(x)} {num(y)} {rot}) (unit {unit}) (exclude_from_sim no) '
             f'(in_bom {"no" if ref.startswith("#") else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"}) '
             f'(uuid "{uid(self.name, ref, key, str(unit))}")\n')
        fields = {"Reference": ref, "Value": value, "Footprint": fp,
                  "Datasheet": uq(props["Datasheet"][2]) if "Datasheet" in props else "",
                  "Description": uq(props["Description"][2]) if "Description" in props else ""}
        if src:
            fields["Source"] = src
        for k, v in fields.items():
            at = kids(props[k], "at")[0] if k in props else ["at", "0", "0", "0"]
            lib_hidden = k in props and ("hide" in dump(props[k]))
            hide = k not in ("Reference", "Value") or lib_hidden or ref.startswith("#") and k == "Reference"
            px, py = float(at[1]), float(at[2])
            if place and k in place:  # two-terminal parts placed by the layout: text beside the body
                fx, fy, just = place[k]
                s += (f'\t\t(property {q(k)} {q(v)} (at {num(fx)} {num(fy)} {rot % 180}) '
                      f'{FONT % ((f"(justify {just})" if just else "") + (" (hide yes)" if hide else ""))})\n')
                continue
            if rot:  # one-pin symbols: keep their text near the pin
                px, py = 0, -5.08 if rot == 180 else 0
            s += (f'\t\t(property {q(k)} {q(v)} (at {num(x + px)} {num(y - py)} {at[3] if len(at) > 3 and not rot else 0}) '
                  f'{FONT % ("(hide yes)" if hide else "")})\n')
        # KiCad creates a random ID for each omitted instance pin during save.
        # Use the same stable identity as the enclosing symbol and distinguish
        # stacked pins even when the library repeats a terminal number.
        counts = {}
        for pin in pins_of(lib_id):
            if pin.unit not in (0, unit):
                continue
            n = counts.get(pin.num, 0)
            counts[pin.num] = n + 1
            pin_id = uid(self.name, ref, key, str(unit), "pin", pin.num, str(n))
            s += f'\t\t(pin {q(pin.num)} (uuid "{pin_id}"))\n'
        s += f'\t\t(instances (project {q(PROJECT)} (path {q(self.path)} (reference {q(ref)}) (unit {unit}))))\n\t)\n'
        return s

    def _net(self, net, x, y, ang, key, uses):
        """Stub and label for one pin end at (x, y); ang is the library pin angle."""
        if net == NC:
            return f'\t(no_connect (at {num(x)} {num(y)}) (uuid "{uid(self.name, key, "nc")}"))\n'
        _, dx, dy, lang = SIDE[ang]
        ex, ey = x + dx * STUB, y + dy * STUB
        s = (f'\t(wire (pts (xy {num(x)} {num(y)}) (xy {num(ex)} {num(ey)})) (stroke (width 0) (type default)) '
             f'(uuid "{uid(self.name, key, "w")}"))\n')
        uses[net] += 1
        if net == "GND":
            self.count["#PWR"] += 1
            rot = {270: 0, 90: 180, 180: 270, 0: 90}[lang]
            return s + self._instance("power:GND", f"#PWR{self.base * 10 + self.count['#PWR']:05d}", "GND", ex, ey,
                                      rot=rot, key=key)
        tail = f'(at {num(ex)} {num(ey)} {lang}) {FONT % f"(justify {JUST[lang]})"} (uuid "{uid(self.name, key, "l")}"))\n'
        if net in RAILS:
            return s + f'\t(global_label {q(net)} (shape passive) {tail}'
        if net in interface(self.name):
            return s + f'\t(hierarchical_label {q(net)} (shape {interface(self.name)[net][0]}) {tail}'
        return s + f'\t(label {q(net)} {tail}'

    # -- layout: parts are drawn wired to what they belong to --
    # Each group is a box. An IC (any part that is not a one- or two-terminal part) sits in it with its left and
    # right pins wired out to "trees": the passives on that pin's net hang off a horizontal bus (pull-ups up to a
    # rail label, shunts down to GND, a series part in line with the next net's tree after it). Pins whose net has
    # no passive in the group keep a stub and a label. Passives that belong to no IC pin are drawn as loose trees
    # rooted at a label; capacitors from a rail to GND form a bank under that rail's label.
    def _ctx(self, parts):
        count = collections.Counter(n for kind, it in self.items if kind == "part" for n in it["nets"].values())
        return dict(free=[p for p in parts if small(p)], count=count, pinnets=set(), iface=interface(self.name))

    def _kids(self, net, ctx, note=None):
        out = []
        for it in ctx["free"]:
            nets = list(it["nets"].values())
            if net not in nets or nets.count(net) > 1:
                continue
            far = next((n for n in nets if n != net), None)
            ok = far in ("GND", None) or far in RAILS and net not in RAILS   # a local supply hangs off a rail
            if net in self.supplies and (not ok or (it.get("note") or None) != (note or None)):
                continue
            out.append((it, far))
        return out

    def _tree(self, net, s, ctx, attached, note=None):
        """Canvas with the bus of `net` starting at (0, 0) and running in direction s (+1 right, -1 left)."""
        kids = self._kids(net, ctx, note)
        for it, _ in kids:
            ctx["free"].remove(it)
        cv = Canvas()
        need = net in self.supplies or net in ctx["iface"] or ctx["count"][net] > len(kids) + attached
        shunts = [(it, far) for it, far in kids if far is None or far == "GND"
                  or far in self.supplies and not it["lib_id"].startswith("Device:L")]
        series = [(it, far) for it, far in kids if (it, far) not in shunts]
        inline = series.pop() if series and not (need and attached) else None
        edge, taps = 0.0, []
        if attached and not need:   # the net's name rides on the first piece of the bus
            taps.append(grid(s * G, s))
            cv.add("label", net, taps[0], 0, 0 if s > 0 else 180)
            edge = taps[0] + s * est(net)

        def column(tw):
            nonlocal edge
            if s > 0:
                x = grid(edge + 2 * G, 1)
                edge = x + G + tw
            else:
                x = grid(edge - 2 * G - tw, -1)
                edge = x - G
            taps.append(x)
            return x

        ups = [k for k in shunts if k[1] != "GND"]
        downs = [k for k in shunts if k[1] == "GND"]
        for i in range(max(len(ups), len(downs))):   # a pull-up above and a pull-down below share a column
            pair = [k for k in (ups[i:i + 1] + downs[i:i + 1])]
            x = column(max(max(text_w(it), est(far) - G if far and far != "GND" else 0) for it, far in pair))
            for it, far in pair:
                fx, fy = cv.small(it, net, (x, 0), 270 if far == "GND" else 90)
                if far == "GND":
                    cv.add("gnd", fx, fy)
                elif far:   # the rail's label lies flat on top of the pull-up
                    cv.add("wire", fx, fy, fx, fy - G, far)
                    cv.add("label", far, fx, fy - G, 0)
        drops = []
        for it, far in series:
            x = column(text_w(it))
            drops.append((x, cv.small(it, net, (x, 0), 270), far))
        if inline:
            it, far = inline
            x = grid(edge + 2 * G, 1) if s > 0 else grid(edge - 2 * G, -1)
            taps.append(x)
            fx, fy = cv.small(it, net, (x, 0), 0 if s > 0 else 180)
            over = grid(max(0, text_w(it) / 2 - abs(fx - x) / 2), 1)   # text wider than the part: wire on
            if over:
                cv.add("wire", fx, fy, fx + s * over, fy, far)
            cv.extend(self._far(far, s, ctx), fx + s * over, fy)
            edge = fx + s * over
        start = 0.0
        if not attached:
            cv.add("label", net, 0, 0, 180 if s > 0 else 0)
        if attached and need:
            x = grid(edge + 2 * G, 1) if s > 0 else grid(edge - 2 * G, -1)
            taps.append(x)
            cv.add("label", net, x, 0, 0 if s > 0 else 180)
        pts = sorted({start, *taps}, key=lambda v: s * v)
        for a, b in zip(pts, pts[1:]):
            cv.add("wire", a, 0, b, 0, net)
        bottom = cv.bbox()[3]
        for x, (fx, fy), far in sorted(drops, key=lambda d: -s * d[0]):
            sub = self._far(far, s, ctx)
            sb = sub.bbox()
            y = max(fy, grid(bottom + G - sb[1], 1))
            if y > fy:
                cv.add("wire", fx, fy, fx, y, far)
            cv.extend(sub, fx, y)
            bottom = y + sb[3]
        if note:
            b = cv.bbox()
            cv.add("text", note, b[0], b[1] - 1.27, 1.27)
        return cv

    def _far(self, net, s, ctx):
        """What hangs on the far end of a series part: the next net's tree, or its label."""
        if (net in self.supplies or net not in ctx["pinnets"]) and self._kids(net, ctx):
            return self._tree(net, s, ctx, True)
        cv = Canvas()
        cv.add("label", net, 0, 0, 0 if s > 0 else 180)
        return cv

    def _cluster(self, item, unit, ctx, blocks=True):
        cv = Canvas()
        cv.add("sym", item, unit, 0, 0, 0)
        ends = {}
        for x, y, a, net, p in place_pins(item, unit, 0, 0, 0):
            if ends.setdefault((x, y, a), net) != net:
                raise SystemExit(f"{self.name}/{item['ref']}: stacked pins at {p.num} need one net")
        trees, done = {"L": [], "R": []}, set()
        for (x, y, a), net in sorted(ends.items(), key=lambda e: (e[0][1], e[0][0])):
            side = SIDE[a][0]
            if (blocks and side in "LR" and net not in ("GND", NC) and net not in done
                    and self._kids(net, ctx)):
                done.add(net)
                trees[side].append((y, x, self._tree(net, -1 if side == "L" else 1, ctx, True)))
            else:
                cv.add("stub", net, x, y, a, f"{item['ref']}/{unit}/{num(x)}/{num(y)}")
        for side, s in (("R", 1), ("L", -1)):
            if not trees[side]:
                continue
            xs = [x for (x, y, a) in ends if SIDE[a][0] == side]
            edge = max(xs) if s > 0 else min(xs)
            lab = max([STUB + (5 if n == "GND" else est(n)) for (x, y, a), n in ends.items()
                       if SIDE[a][0] == side and n != NC and n not in done] + [0])
            col0 = grid(edge + s * (lab + G), s)
            placed, prev = [], -1e9
            for y, x, t in trees[side]:
                b = t.bbox()
                ty = y if y + b[1] >= prev + G else grid(prev + G - b[1], 1)
                placed.append((y, x, t, ty))
                prev = ty + b[3]
            jogs = [p for p in placed if p[3] != p[0]]
            root = col0 + s * (len(jogs) + 1) * G if jogs else col0
            for y, x, t, ty in placed:
                net = ends[(x, y, next(a for (xx, yy, a) in ends if (xx, yy) == (x, y)))]
                if ty == y:
                    cv.add("wire", x, y, root, y, net)
                else:
                    cx = col0 + s * (len(jogs) - jogs.index((y, x, t, ty))) * G
                    cv.add("wire", x, y, cx, y, net)
                    cv.add("wire", cx, y, cx, ty, net)
                    cv.add("wire", cx, ty, root, ty, net)
                cv.extend(t, root, ty)
        return cv

    def _group_canvas(self, title, notes, items):
        parts = [it for kind, it in items if kind == "part"]
        ctx = self._ctx(parts)
        big = [it for it in parts if not small(it)]
        ctx["pinnets"] = {n for it in big for n in it["nets"].values()}
        elems = []
        for it in big:
            for unit in sorted({p.unit for p in pins_of(it["lib_id"]) if p.unit}) or [1]:
                elems.append(self._cluster(it, unit, ctx))
        for it in parts:
            if it not in ctx["free"]:
                continue
            nets = list(it["nets"].values())
            if set(nets) == {NC}:  # Isolated one-pin footprints must never share a label.
                ctx["free"].remove(it)
                elems.append(self._cluster(it, 1, ctx, blocks=False))
                continue
            if set(nets) == {"GND"}:     # PWR_FLAG on GND
                ctx["free"].remove(it)
                cv = Canvas()
                cv.small(it, "GND", (0, 0), 90)
                cv.add("gnd", 0, 0)
                elems.append(cv)
                continue
            sig = [n for n in nets if n != "GND" and n not in self.supplies]
            root = (sig or [n for n in nets if n != "GND" and n not in RAILS] or [n for n in nets if n != "GND"])[0]
            if root in self.supplies:
                elems.append(self._tree(root, 1, ctx, False, it.get("note")))
            else:
                elems.append(self._tree(root, 1, ctx, False))
        for it in list(ctx["free"]):     # anything the rules above did not take: stubs and labels
            ctx["free"].remove(it)
            elems.append(self._cluster(it, 1, ctx, blocks=False))
        for kind, it in items:
            if kind == "park":
                cv = Canvas()
                for i, net in enumerate(it):
                    cv.add("label", net, 0, G * i, 180)
                elems.append(cv)
        # pack the elements in rows
        width = max([240] + [e.bbox()[2] - e.bbox()[0] for e in elems])
        box, x, y, row = Canvas(), 0.0, 12.7, 0.0
        for e in elems:
            b = e.bbox()
            w, h = b[2] - b[0], b[3] - b[1]
            if x > 0 and x + w > width:
                x, y, row = 0.0, y + row + 2 * G, 0.0
            box.extend(e, grid(x - b[0], 1), grid(y - b[1], 1))
            x, row = x + w + 3 * G, max(row, h)
        box.add("title", title, 0, 3.81 - 2.54 * len(notes), 2.54)
        for i, note in enumerate(notes):
            box.add("text", note, 0, 6.35 - 2.54 * (len(notes) - 1 - i), 1.27)
        return box

    def _layout(self):
        # nets drawn like rails: the global rails and the local supplies that carry a PWR_FLAG
        self.supplies = RAILS | {n for kind, it in self.items if kind == "part" and it["lib_id"] == "power:PWR_FLAG"
                                 for n in it["nets"].values()} - {"GND"}
        groups, cur = [], None
        for kind, item in self.items:
            if kind == "group":
                title, _, note = item.partition(" - ")
                cur = next((g for g in groups if g[0] == title), None)   # the same title again adds to that group
                if cur is None:
                    cur = [title, [], []]
                    groups.append(cur)
                if note:
                    cur[1].append(note)
            else:
                cur[2].append((kind, item))
        return [self._group_canvas(*g) for g in groups]

    def _page(self, boxes, pw, ph):
        left, top, width = 20.32, 20.32, pw - 20
        page, x, y, shelf, fits = Canvas(), left, top, 0.0, True
        for box in boxes:
            b = box.bbox()
            bw, bh = b[2] - b[0], b[3] - b[1]
            if x + bw > width and x > left:
                x, y, shelf = left, y + shelf + 10.16, 0.0
            page.extend(box, grid(x - b[0], 1), grid(y - b[1], 1))
            fits &= y + bh < ph - 15 and not (x + bw > pw - 200 and y + bh > ph - 55)
            x, shelf = x + bw + 12.7, max(shelf, bh)
        return page if fits else None

    def _emit(self, page):
        body, libs, uses, iface, n = "", {"power:GND"}, collections.Counter(), interface(self.name), 0
        self.count["#PWR"] = 0
        points = collections.Counter()   # connection points, for junctions
        segs = []
        for kind, *a in page.p:
            n += 1
            key = f"{kind}/{n}"
            if kind == "sym":
                it, unit, x, y, rot = a
                libs.add(it["lib_id"])
                body += self._instance(it["lib_id"], it["ref"], it["value"], x, y, unit, rot, it["fp"], it["src"],
                                       it["dnp"], place=small_fields(it, x, y, rot) or big_fields(it, unit, x, y))
                for px, py, _, net, _ in place_pins(it, unit, x, y, rot):
                    points[(px, py)] += 1
            elif kind == "stub":
                net, x, y, ang, k = a
                body += self._net(net, x, y, ang, k, uses)
                if net != NC:
                    _, dx, dy, _ = SIDE[ang]
                    segs.append((x, y, x + dx * STUB, y + dy * STUB))
            elif kind == "wire":
                x1, y1, x2, y2, net = a
                if (x1, y1) == (x2, y2):
                    continue
                segs.append((x1, y1, x2, y2))
                body += (f'\t(wire (pts (xy {num(x1)} {num(y1)}) (xy {num(x2)} {num(y2)})) (stroke (width 0) '
                         f'(type default)) (uuid "{uid(self.name, key)}"))\n')
            elif kind == "label":
                net, x, y, ang = a
                uses[net] += 1
                tail = (f'(at {num(x)} {num(y)} {ang}) {FONT % f"(justify {JUST[ang]})"} '
                        f'(uuid "{uid(self.name, key)}"))\n')
                if net in RAILS:
                    body += f'\t(global_label {q(net)} (shape passive) {tail}'
                elif net in iface:
                    body += f'\t(hierarchical_label {q(net)} (shape {iface[net][0]}) {tail}'
                else:
                    body += f'\t(label {q(net)} {tail}'
            elif kind == "gnd":
                x, y = a
                self.count["#PWR"] += 1
                body += self._instance("power:GND", f"#PWR{self.base * 10 + self.count['#PWR']:05d}", "GND", x, y,
                                       key=key)
            elif kind in ("text", "title"):
                text, x, y, size = a
                bold = "(bold yes)" if kind == "title" else ""
                body += (f'\t(text {q(text)} (exclude_from_sim no) (at {num(x)} {num(y)} 0) (effects (font (size '
                         f'{size} {size}) {bold}) (justify left bottom)) (uuid "{uid(self.name, key)}"))\n')
        for x1, y1, x2, y2 in segs:
            points[(x1, y1)] += 1
            points[(x2, y2)] += 1
        for (x, y), c in points.items():
            if c >= 3:
                body += f'\t(junction (at {num(x)} {num(y)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(self.name, "j", num(x), num(y))}"))\n'
            for x1, y1, x2, y2 in segs:   # a point inside a wire would join it without a visible reason
                if (min(x1, x2) < x < max(x1, x2) and y1 == y2 == y) or (min(y1, y2) < y < max(y1, y2) and x1 == x2 == x):
                    raise SystemExit(f"{self.name}: connection point ({num(x)}, {num(y)}) lies inside a wire")
        return body, libs, uses

    def render(self):
        boxes = self._layout()
        for paper, pw, ph in PAPERS:
            page = self._page(boxes, pw, ph)
            if page:
                break
        body, libs, uses = self._emit(page)
        iface = interface(self.name)
        pins = collections.Counter(n for kind, it in self.items if kind == "part" for n in it["nets"].values())
        parked = {n for kind, it in self.items if kind == "park" for n in it}
        unused = [n for n in iface if not pins[n] and n not in parked]
        single = [n for n, c in pins.items() if c == 1 and n not in iface and n not in RAILS and n not in ("GND", NC)
                  and n not in self.single_ok]
        if self.items and (unused or single):
            raise SystemExit(f"{self.name}: unused hierarchical nets {unused}; local nets on one pin only {single}")
        if not self.items:  # not drawn yet: list the hierarchical labels only
            for i, (net, (shape, _)) in enumerate(iface.items()):
                body += (f'\t(hierarchical_label {q(net)} (shape {shape}) (at 50.8 {num(38.1 + 2.54 * i)} 180) '
                         f'{FONT % "(justify right)"} (uuid "{uid(self.name, "hl", net)}"))\n')
            libs = set()
        lib_text = "".join("\t\t" + dump(lib_symbol(l)) + "\n" for l in sorted(libs))
        return header(self.name, self.name, paper).replace("\t(lib_symbols)\n", f"\t(lib_symbols\n{lib_text}\t)\n") \
            + body + "\t(embedded_fonts no)\n)\n"


G = 2.54


def grid(v, s):
    """v on the 1.27 mm grid, rounded away from the origin in direction s."""
    k = v / 1.27
    return round((math.ceil(k - 1e-6) if s > 0 else math.floor(k + 1e-6)) * 1.27, 4)


def rot_pt(x, y, r):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[r % 360]


def place_pins(it, unit, x, y, rot):
    """(x, y, side angle, net, pin) of every pin end of one placed unit, in sheet coordinates."""
    out = []
    for p in pins_of(it["lib_id"]):
        if p.unit in (0, unit):
            rx, ry = rot_pt(p.x, p.y, rot)
            out.append((round(x + rx, 4), round(y - ry, 4), (p.ang + rot) % 360, it["nets"][p.num], p))
    return out


def small(it):
    """One-terminal parts and two-terminal parts with the pins on opposite ends: drawn inside trees."""
    pins = pins_of(it["lib_id"])
    if len(pins) == 1:
        return True
    if len(pins) != 2:
        return False
    a, b = pins
    return (a.ang - b.ang) % 360 == 180 and (a.x == b.x or a.y == b.y)


def text_w(it):
    return 1.25 * max(len(it["ref"]), len(it["value"])) + 1


def small_fields(it, x, y, rot):
    """Reference and value beside a rotated two-terminal part; None keeps the library positions."""
    if not small(it) or len(pins_of(it["lib_id"])) == 1:
        return None
    a, b = place_pins(it, 1, x, y, rot)[:2]
    if a[0] == b[0]:   # vertical
        just = "right" if rot == 180 else "left"   # KiCad mirrors the justification of a part turned upside down
        return {"Reference": (x + 2.54, y - 1.27, just), "Value": (x + 2.54, y + 1.27, just)}
    return {"Reference": (x, y - 3.175, None), "Value": (x, y + 3.175, None)}


def body_rect(it, unit):
    """(x0, y0, x1, y1) in sheet coordinates relative to the symbol of a big part's body, or None."""
    name = it["lib_id"].split(":", 1)[1]
    for u in kids(lib_symbol(it["lib_id"]), "symbol"):
        n, style = map(int, uq(u[1])[len(name) + 1:].split("_"))
        if n in (0, unit) and style <= 1:
            for r in kids(u, "rectangle"):
                (x0, y0), (x1, y1) = [map(float, kids(r, k)[0][1:3]) for k in ("start", "end")]
                if abs(x1 - x0) > 6:
                    return min(x0, x1), -max(y0, y1), max(x0, x1), -min(y0, y1)
    return None


def big_fields(it, unit, x, y):
    if small(it) or any(SIDE[p[2]][0] == "T" for p in place_pins(it, unit, 0, 0, 0)):
        return None
    r = body_rect(it, unit)
    if not r:
        return None
    return {"Reference": (x + r[0], y + r[1] - 3.81, "left bottom"), "Value": (x + r[0], y + r[1] - 1.27, "left bottom")}


class Canvas:
    """Drawing primitives in local coordinates."""
    def __init__(self):
        self.p = []

    def add(self, *prim):
        self.p.append(tuple(round(v, 4) if isinstance(v, float) else v for v in prim))

    def extend(self, other, dx, dy):
        for kind, *a in other.p:
            if kind in ("sym",):
                it, unit, x, y, rot = a
                self.p.append((kind, it, unit, round(x + dx, 4), round(y + dy, 4), rot))
            elif kind == "stub":
                net, x, y, ang, k = a
                self.p.append((kind, net, round(x + dx, 4), round(y + dy, 4), ang, k))
            elif kind == "wire":
                x1, y1, x2, y2, net = a
                self.p.append((kind, round(x1 + dx, 4), round(y1 + dy, 4), round(x2 + dx, 4), round(y2 + dy, 4), net))
            elif kind == "label":
                net, x, y, ang = a
                self.p.append((kind, net, round(x + dx, 4), round(y + dy, 4), ang))
            elif kind == "gnd":
                self.p.append((kind, round(a[0] + dx, 4), round(a[1] + dy, 4)))
            else:
                text, x, y, size = a
                self.p.append((kind, text, round(x + dx, 4), round(y + dy, 4), size))

    def small(self, it, net, pt, target):
        """Place a one- or two-terminal part with its pin on `net` at pt, that pin facing `target`
        (side angle: 90 = pin at the bottom, 270 = at the top, 0 = on the left, 180 = on the right).
        Returns the far pin's end (or pt for a one-terminal part)."""
        pins = [p for p in pins_of(it["lib_id"])]
        near = next(p for p in pins if it["nets"][p.num] == net)
        r = (target - near.ang) % 360
        nx, ny = rot_pt(near.x, near.y, r)
        ox, oy = round(pt[0] - nx, 4), round(pt[1] + ny, 4)
        self.add("sym", it, 1, ox, oy, r)
        for x, y, _, n, p in place_pins(it, 1, ox, oy, r):
            if p is not near:
                return x, y
        return pt

    def bbox(self):
        xs, ys = [], []
        for kind, *a in self.p:
            if kind == "sym":
                it, unit, x, y, rot = a
                pp = place_pins(it, unit, x, y, rot)
                px, py = [p[0] for p in pp], [p[1] for p in pp]
                if small(it):
                    tw = text_w(it)
                    if len(pp) == 1:
                        xs += [x - 2, x + 2 + tw]; ys += [y - 5.08, y]
                    elif pp[0][0] == pp[1][0]:
                        xs += [x - 2.54, x + 2.54 + tw]; ys += py
                    else:
                        xs += px + [x - tw / 2, x + tw / 2]; ys += [y - 4.5, y + 4.5]
                else:
                    xs += [min(px) - 1.27, max(px) + 1.27]
                    ys += [min(py) - 1.27, max(py) + 1.27]
                    props, bf = props_of(it["lib_id"]), big_fields(it, unit, x, y)
                    for k, v in (("Reference", it["ref"]), ("Value", it["value"])):
                        if bf:
                            fx, fy = bf[k][:2]
                            xs += [fx, fx + len(v) * 1.1]; ys += [fy - 1.5, fy]
                            continue
                        at = kids(props[k], "at")[0]
                        fx, fy = x + float(at[1]), y - float(at[2])
                        xs += [fx - len(v) * 0.6, fx + len(v) * 0.6]; ys += [fy - 1.27, fy + 1.27]
            elif kind == "stub":
                net, x, y, ang, _ = a
                _, dx, dy, _ = SIDE[ang]
                L = 0 if net == NC else STUB + (5.08 if net == "GND" else est(net))
                xs += [x, x + dx * L, x - 1, x + 1]; ys += [y, y + dy * L, y - 1, y + 1]
            elif kind == "wire":
                xs += [a[0], a[2]]; ys += [a[1], a[3]]
            elif kind == "label":
                net, x, y, ang = a
                L = est(net)
                d = {0: (1, 0), 180: (-1, 0), 90: (0, -1), 270: (0, 1)}[ang]
                xs += [x, x + d[0] * L, x - 1, x + 1]; ys += [y, y + d[1] * L, y - 1, y + 1]
            elif kind == "gnd":
                xs += [a[0] - 1.5, a[0] + 1.5]; ys += [a[1], a[1] + 5]
            else:
                text, x, y, size = a
                xs += [x, x + len(text) * size * 0.85]; ys += [y - size * 1.3, y]
        return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)


def header(name, title, paper="A3"):
    return f"""(kicad_sch
	(version 20250114)
	(generator "eeschema")
	(generator_version "9.0")
	(uuid "{uid('sheet', name)}")
	(paper "{paper}")
	(title_block
		(title "{TITLE} - {title}")
		(date "{DATE}")
		(rev "{REV}")
		(company "Maratus")
		(comment 1 "Rev {REV} prototype. Pending CAM and bench verification.")
		(comment 2 "Generated by tools/sch.py from tools/sheets/. Do not edit by hand.")
	)
	(lib_symbols)
"""


def root():
    """Top sheet: seven sheet symbols, every sheet pin on a stub with a local label."""
    def rows(name):  # pins of one sheet symbol, grouped by peer sheet, None = gap
        by_peer = collections.defaultdict(list)
        for net, (shape, peer) in interface(name).items():
            by_peer[peer].append((net, shape))
        cols = (["power", "wifi", "ethernet"], ["display", "misc", "expansion"]) if name == "p4-core" \
            else (["p4-core"] + [p for p in by_peer if p != "p4-core"], [])
        return [sum(([None] + by_peer[p] for p in col if p in by_peer), [])[1:] for col in cols]

    place = {"p4-core": (165.1, 38.1, 50.8)}
    for col_x, names in ((50.8, ["power", "wifi", "ethernet"]), (320.04, ["display", "misc", "expansion"])):
        y = 38.1
        for n in names:
            place[n] = (col_x, y, 45.72)
            y += 2.54 * (len(rows(n)[0]) + 1) + 15.24
    body, sheets = "", ""
    for page, name in enumerate(SHEETS, start=2):
        x, y0, w = place.get(name, (50.8, 38.1 + 30.48 * (page - 2), 45.72))     # other projects: one column
        left, right = rows(name)
        if name in ("power", "wifi", "ethernet"):  # left column: pins face p4-core
            left, right = [], left
        h = 2.54 * (max(len(left), len(right)) + 1)
        pins = ""
        for col, px, ang, just, dx in ((left, x, 180, "left", -5.08), (right, x + w, 0, "right", 5.08)):
            for i, row in enumerate(col):
                if not row:
                    continue
                net, shape = row
                py = y0 + 2.54 * (i + 1)
                pins += (f'\t\t(pin {q(net)} {shape} (at {num(px)} {num(py)} {ang}) (uuid "{uid("root", name, "pin", net)}") '
                         f'{FONT % f"(justify {just})"})\n')
                body += (f'\t(wire (pts (xy {num(px)} {num(py)}) (xy {num(px + dx)} {num(py)})) '
                         f'(stroke (width 0) (type default)) (uuid "{uid("root", name, "wire", net)}"))\n')
                body += (f'\t(label {q(net)} (at {num(px + dx)} {num(py)} {180 if dx < 0 else 0}) '
                         f'{FONT % ("(justify right bottom)" if dx < 0 else "(justify left bottom)")} '
                         f'(uuid "{uid("root", name, "label", net)}"))\n')
        sheets += f"""	(sheet (at {num(x)} {num(y0)}) (size {num(w)} {num(h)})
		(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)
		(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000))
		(uuid "{uid('root', 'sheet', name)}")
		(property "Sheetname" {q(name)} (at {num(x)} {num(y0 - 0.7116)} 0) {FONT % "(justify left bottom)"})
		(property "Sheetfile" {q(name + ".kicad_sch")} (at {num(x)} {num(y0 + h + 0.5846)} 0) {FONT % "(justify left top)"})
{pins}		(instances (project {q(PROJECT)} (path "/{uid('sheet', PROJECT)}" (page "{page}"))))
	)
"""
    return (header(PROJECT, "top level") + body + sheets
            + '\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n')


def check_links():
    def col(name, i):
        with open(ROOT / "hardware" / "inputs" / name, newline="") as f:
            return [r[i] for r in list(csv.reader(f))[1:]]
    p4, c5 = col("maratus-core-gpio-map.csv", 2), col("maratus-core-c5-pin-map.csv", 2)
    names = [l[0] for l in LINKS]
    assert len(names) == len(set(names)), "duplicate net in LINKS"
    for net, a, _, b, _ in LINKS:
        assert a in SHEETS and b in SHEETS and a != b, net
        assert a != "p4-core" or net in p4, f"{net} is not a net in the P4 gpio map"
        assert b != "wifi" or net in c5, f"{net} is not a net in the C5 pin map"


def gen():
    sys.path.insert(0, str(ROOT / "tools"))
    check_links()
    importlib.import_module("maratus_lib").write()
    files = {f"{PROJECT}.kicad_sch": root()}
    for name in SHEETS:
        sheet, mod = Sheet(name), ROOT / "tools" / "sheets" / f"{name.replace('-', '_')}.py"
        if mod.exists():
            importlib.import_module(f"sheets.{mod.stem}").build(sheet)
        files[f"{name}.kicad_sch"] = sheet.render()
        print(f"  {name}: {sum(k == 'part' for k, _ in sheet.items)} parts")
    for fname, text in files.items():
        (CORE / fname).write_text(text)
        subprocess.run(["kicad-cli", "sch", "upgrade", "--force", str(CORE / fname)], check=True,
                       stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    if sys.argv[1:2] == ["gen"]:
        gen()
    elif sys.argv[1:2] == ["pins"]:
        for lib_id in sys.argv[2:]:
            pr = props_of(lib_id)
            print(f"{lib_id}  footprint={uq(pr['Footprint'][2])!r}  filters={uq(pr['ki_fp_filters'][2]) if 'ki_fp_filters' in pr else ''!r}")
            print(f"  datasheet={uq(pr['Datasheet'][2])}")
            for p in sorted(pins_of(lib_id), key=lambda p: (p.unit, [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', p.num)])):
                print(f"  {p.num:>4} {p.name:<22} {p.etype:<14} unit {p.unit} at ({p.x:g}, {p.y:g}) {p.ang}{' hidden' if p.hidden else ''}")
    else:
        sys.exit(__doc__)

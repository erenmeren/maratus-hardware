"""Project symbols drawn from datasheets -> hardware/lib/maratus/maratus.kicad_sym.

One entry per part that has no symbol in KiCad's or Espressif's library. Every entry names the
datasheet file in docs/reference/ and the source of the pin numbers.
Pin tuples: (number, name, electrical type). Written by `python3 tools/sch.py gen`.
The same run writes hardware/lib/maratus/maratus.pretty (footprints that are PCB features, not parts).
"""
import os
import pathlib
import re
import subprocess
import uuid

OUT = pathlib.Path(__file__).resolve().parent.parent / "hardware" / "lib" / "maratus" / "maratus.kicad_sym"

SYMBOLS = {
    "TPS7A2033DBV": dict(
        description="3.3 V PHY supply",
        footprint="Package_TO_SOT_SMD:SOT-23-5", datasheet="https://www.ti.com/lit/ds/symlink/tps7a20.pdf",
        source="TI TPS7A20 Fig 4-4, DBV",
        left=[("1", "IN", "power_in"), ("3", "EN", "input")],
        right=[("5", "OUT", "power_out"), ("4", "NC", "passive")],
        bottom=[("2", "GND", "power_in")],
    ),
    "TPS3700DSE": dict(
        description="400 mV window comparator with two open drain outputs, 1.5 mm WSON",
        footprint="maratus:WSON-6_1.5x1.5mm_P0.5mm_Dot",
        datasheet="https://www.ti.com/lit/ds/symlink/tps3700.pdf",
        source="TI TPS3700, Pin Functions, DSE",
        left=[("2", "VDD", "power_in"), ("4", "INA+", "input"), ("3", "INB-", "input")],
        right=[("6", "OUTA", "open_collector"), ("1", "OUTB", "open_collector")],
        bottom=[("5", "GND", "power_in")],
    ),
    "TPS3700DDC": dict(
        description="400 mV window comparator with two open drain outputs",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        datasheet="https://www.ti.com/lit/ds/symlink/tps3700.pdf",
        source="TI TPS3700, Pin Functions, DDC",
        left=[("5", "VDD", "power_in"), ("3", "INA+", "input"), ("4", "INB-", "input")],
        right=[("1", "OUTA", "open_collector"), ("6", "OUTB", "open_collector")],
        bottom=[("2", "GND", "power_in")],
    ),
    "TS3USB31ERSE": dict(
        description="USB 2.0 bus switch with power-off isolation",
        footprint="maratus:TI_RSE0008A",
        datasheet="https://www.ti.com/lit/ds/symlink/ts3usb31e.pdf",
        source="TI TS3USB31E, Pin Functions, RSE",
        left=[("8", "VCC", "power_in"), ("1", "OE", "input"), ("2", "HSD+", "passive"), ("6", "HSD-", "passive")],
        right=[("3", "D+", "passive"), ("5", "D-", "passive"), ("7", "NC", "passive")],
        bottom=[("4", "GND", "power_in")],
    ),
    "TLV803EA29DBZ": dict(
        description="2.93 V supervisor, 200 ms, open drain, active low, standard DBZ pinout",
        footprint="Package_TO_SOT_SMD:SOT-23",
        datasheet="https://www.ti.com/lit/ds/symlink/tlv803e.pdf",
        source="TI SLVSES2J Table 6-1 DBZ (standard pinout)",
        left=[("3", "VDD", "power_in")], right=[("2", "~{RESET}", "open_collector")],
        bottom=[("1", "GND", "power_in")],
    ),
    "TPS259474ARPW": dict(
        description="2.7 to 23 V eFuse, 28 mOhm: slew-rate start, over-voltage cut-off, circuit breaker with automatic retry, reverse blocking",
        footprint="maratus:TI_RPW0010A",
        datasheet="https://www.ti.com/lit/ds/symlink/tps25947.pdf",
        source="tps25947.pdf Rev. C p.5-6 Table 5-1, RPW, TPS259474x",
        left=[("5", "IN", "power_in"), ("1", "EN/UVLO", "input"), ("2", "OVLO", "input"), ("10", "ITIMER", "passive"), ("7", "DVDT", "passive")],
        right=[("6", "OUT", "power_out"), ("3", "PG", "open_collector"), ("4", "PGTH", "input"), ("9", "ILM", "passive")],
        bottom=[("8", "GND", "power_in")],
    ),
    "TPS2121RUX": dict(
        description="2.8-22 V priority power mux, seamless switchover, VQFN-HR-12 (RUX)",
        footprint="Package_DFN_QFN:Texas_VQFN-HR-12_2x2.5mm_P0.5mm",
        datasheet="https://www.ti.com/lit/ds/symlink/tps2121.pdf",
        source="docs/reference/tps2121.pdf p.4-5 (Pin Functions, TPS2121 VQFN-HR column)",
        left=[("7", "IN1", "power_in"), ("6", "PR1", "input"), ("5", "OV1", "input"),
              ("2", "IN2", "power_in"), ("3", "CP2", "input"), ("4", "OV2", "input")],
        # two OUT pads: only one is power_out, or ERC reports two outputs on one net
        right=[("1", "OUT", "power_out"), ("8", "OUT", "passive"), ("9", "ST", "open_collector"),
               ("10", "ILM", "passive"), ("11", "SS", "passive")],
        bottom=[("12", "GND", "power_in")],
    ),
    "TPS2553DBV": dict(
        description="Adjustable current-limited power switch, active-high enable, auto retry, SOT-23-6",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        datasheet="https://www.ti.com/lit/ds/symlink/tps2553.pdf",
        source="docs/reference/tps2553.pdf p.4 (Figure 5-1 DBV, Table 5-1 TPS2553 SOT-23 column)",
        left=[("1", "IN", "power_in"), ("3", "EN", "input")],
        right=[("6", "OUT", "power_out"), ("4", "~{FAULT}", "open_collector"), ("5", "ILIM", "passive")],
        bottom=[("2", "GND", "power_in")],
    ),
    "IP101GRI": dict(
        description="10/100 Ethernet PHY, MII/RMII, QFN-32 4x4 mm, -40 to 85 C. Ground is the exposed pad only.",
        footprint="Package_DFN_QFN:QFN-32-1EP_4x4mm_P0.4mm_EP2.65x2.65mm",
        datasheet="IP101G-DS-R01 (IC Plus)",
        source="docs/reference/IP101G_preliminary_datasheet_lcsc.pdf p.10 (Figure 3 pin diagram), p.16-18 (pin "
               "description), p.64 (package: 4x4 mm, 0.4 mm pitch, exposed pad 2.60-2.75 mm)",
        left=[("32", "RESET_N", "input"), ("22", "MDC", "input"), ("23", "MDIO", "bidirectional"),
              ("5", "TXEN", "input"), ("9", "TXD0", "input"), ("8", "TXD1", "input"), ("7", "TXD2", "input"),
              ("6", "TXD3", "input"), ("1", "TXER/FXSD", "input"), ("10", "TXCLK/50M_CLKI", "bidirectional"),
              ("14", "RXCLK/50M_CLKO", "output"), ("19", "RXDV/CRS_DV/FX_HEN", "bidirectional"),
              ("18", "RXD0", "output"), ("17", "RXD1", "output"), ("16", "RXD2", "output"), ("15", "RXD3", "output"),
              ("21", "RXER/INTR_32", "bidirectional"), ("20", "CRS/LEDMOD", "bidirectional"),
              ("4", "COL/RMII", "bidirectional")],
        right=[("30", "MDI_TP", "bidirectional"), ("29", "MDI_TN", "bidirectional"), ("27", "MDI_RP", "bidirectional"),
               ("26", "MDI_RN", "bidirectional"), ("2", "X1", "input"), ("3", "X2", "output"),
               ("25", "ISET", "passive"), ("28", "REGOUT", "power_out"), ("11", "LED0/PHY_AD0", "bidirectional"),
               ("12", "LED3/PHY_AD3", "bidirectional"), ("24", "TEST_ON", "input")],
        top=[("31", "AVDD33", "power_in"), ("13", "VDDIO", "power_in")],
        bottom=[("33", "GND", "power_in")],
    ),
    "TPS61169DCK": dict(
        description="38 V boost WLED driver, 204 mV feedback, PWM dimming on CTRL, SC-70-5 (DCK)",
        footprint="Package_TO_SOT_SMD:SOT-353_SC-70-5",
        datasheet="https://www.ti.com/lit/ds/symlink/tps61169.pdf",
        source="docs/reference/tps61169.pdf p.3 (pin configuration and functions, DCK package)",
        left=[("5", "VIN", "power_in"), ("4", "CTRL", "input")],
        right=[("1", "SW", "passive"), ("3", "FB", "input")],
        bottom=[("2", "GND", "power_in")],
    ),
    "FS-1340": dict(
        description="Speaker 8 ohm 1 W, 13x13x4 mm, surface mount",
        footprint="maratus:Speaker_FUET_FS-1340_13x13mm",
        datasheet="https://www.lcsc.com/product-detail/C482342.html",
        source="docs/reference/fuet_fs-1340.pdf p.6 (outline), docs/reference/cms-131304-smt-tr.pdf p.2 (lands, their names)",
        left=[("1", "+", "passive"), ("2", "-", "passive")],
        right=[("3", "GND", "passive"), ("4", "NC", "no_connect")],
    ),
    "MAX98357AETE": dict(
        description="Mono class D audio amplifier with I2S input, 2.5 to 5.5 V, TQFN-16 3x3 mm",
        footprint="Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm",
        datasheet="https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf",
        source="docs/reference/max98357a.pdf p.15 (Pin Configurations and Pin Description, TQFN column)",
        left=[("16", "BCLK", "input"), ("14", "LRCLK", "input"), ("1", "DIN", "input"), ("4", "SD_MODE", "input"),
              ("2", "GAIN_SLOT", "input"), ("5", "NC", "no_connect"), ("6", "NC", "no_connect")],
        right=[("9", "OUTP", "output"), ("10", "OUTN", "output"), ("12", "NC", "no_connect"), ("13", "NC", "no_connect")],
        top=[("7", "VDD", "power_in"), ("8", "VDD", "power_in")],
        bottom=[("3", "GND", "power_in"), ("11", "GND", "power_in"), ("15", "GND", "power_in"), ("17", "GND", "power_in")],
    ),
}

FONT = "(effects (font (size 1.27 1.27))%s)"


def symbol(name, description, footprint, datasheet, source, left=(), right=(), bottom=(), top=()):
    rows = max(len(left), len(right))
    longest = lambda col: max([len(p[1]) for p in col] + [2])
    hw = max(7.62, 2.54 * (max(len(top), len(bottom)) // 2 + 1), 0.55 * (longest(left) + longest(right)) + 2.54)
    hw = 2.54 * round(hw / 2.54 + 0.49)
    hh = 2.54 * (rows // 2 + 1)
    pins = ""

    def pin(p, x, y, ang):
        return (f'(pin {p[2]} line (at {x:g} {y:g} {ang}) (length 2.54) '
                f'(name "{p[1]}" {FONT % ""}) (number "{p[0]}" {FONT % ""}))\n')
    for col, x, ang in ((left, -hw - 2.54, 0), (right, hw + 2.54, 180)):
        for i, p in enumerate(col):
            pins += pin(p, x, hh - 2.54 * (i + 1), ang)
    for col, y, ang in ((bottom, -hh - 2.54, 90), (top, hh + 2.54, 270)):
        for i, p in enumerate(col):
            pins += pin(p, 2.54 * (i - (len(col) - 1) // 2), y, ang)
    hide = " (hide yes)"
    return f"""(symbol "{name}" (exclude_from_sim no) (in_bom yes) (on_board yes)
(property "Reference" "U" (at {-hw:g} {hh + 3.81:g} 0) {FONT % " (justify left)"})
(property "Value" "{name}" (at {-hw:g} {hh + 1.27:g} 0) {FONT % " (justify left)"})
(property "Footprint" "{footprint}" (at 0 0 0) {FONT % hide})
(property "Datasheet" "{datasheet}" (at 0 0 0) {FONT % hide})
(property "Description" "{description}" (at 0 0 0) {FONT % hide})
(property "Source" "{source}" (at 0 0 0) {FONT % hide})
(symbol "{name}_0_1" (rectangle (start {-hw:g} {hh:g}) (end {hw:g} {-hh:g}) (stroke (width 0.254) (type default)) (fill (type background))))
(symbol "{name}_1_1"
{pins}))
"""


def p4x_symbol():
    """Espressif KiCad library, CC BY-SA 4.0 with KiCad exception. See hardware/lib/espressif/LICENSE.md."""
    from copy import deepcopy
    from sch import dump, kids, load_lib, uq
    sym = deepcopy(load_lib("PCM_Espressif")["ESP32-P4X"])
    # ESP32-P4 datasheet, Power Supply Pins. Check names AND numbers before updating electrical types.
    expected = {"101": "VDD_ANA", "102": "VDD_BAT"}
    for unit in kids(sym, "symbol"):
        for pin in kids(unit, "pin"):
            number = uq(kids(pin, "number")[0][1])
            if number in expected:
                if uq(kids(pin, "name")[0][1]) != expected.pop(number):
                    raise ValueError("Recheck P4X power pin mapping after library update")
                pin[1] = "power_in"
    if expected:
        raise ValueError("Missing P4X power pins")
    return dump(sym)


def write():
    text = ('(kicad_symbol_lib (version 20241209) (generator "maratus_tools") (generator_version "9.0")\n'
            + p4x_symbol() + "".join(symbol(n, **d) for n, d in SYMBOLS.items()) + ")\n")
    tmp = OUT.with_suffix(".tmp.kicad_sym")
    tmp.write_text(text)
    subprocess.run(["kicad-cli", "sym", "upgrade", "--force", str(tmp)], check=True, stdout=subprocess.DEVNULL)
    os.replace(tmp, OUT)  # atomic: a parallel reader never sees a half-written library
    PRETTY.mkdir(exist_ok=True)
    (PRETTY / f"{CONTACT}.kicad_mod").write_text(contact())
    (PRETTY / f"{FH34}.kicad_mod").write_text(fh34srj20())
    (PRETTY / f"{SPEAKER}.kicad_mod").write_text(speaker())
    # KiCad Connector_RJ, CC BY-SA 4.0 with KiCad exception. Stop the silk at the panel edge.
    from sch import KICAD_FP
    # Derived from KiCad Connector_USB, CC BY-SA 4.0 with the KiCad library exception.
    # GCT USB4105 drawing sheet 1. Keep locator drills, pad centres and 0.60 x 1.15 mm
    # envelopes. Round the four overlapping ground lands to r=0.24 mm at the locators.
    usb = "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"
    local = "USB4105_GF_A_R024"
    text = (KICAD_FP / "Connector_USB.pretty" / f"{usb}.kicad_mod").read_text().replace(usb, local, 1)
    for pad in ("A1", "A12", "B1", "B12"):
        start = text.index(f'(pad "{pad}" smd roundrect')
        stop = text.index("\n\t)", start)
        land = text[start:stop]
        if "(size 0.6 1.15)" not in land or "(roundrect_rratio 0.25)" not in land:
            raise ValueError(f"USB4105 {pad} library geometry changed")
        text = text[:start] + land.replace("(roundrect_rratio 0.25)", "(roundrect_rratio 0.4)") + text[stop:]
    (PRETTY / f"{local}.kicad_mod").write_text(text)
    jack = (KICAD_FP / "Connector_RJ.pretty" / "RJ45_Wuerth_7499010121A_Horizontal.kicad_mod").read_text()
    jack = jack.replace("RJ45_Wuerth_7499010121A_Horizontal", "RJ45_Wuerth_7499010121A_Edge", 1)
    for side in ("12.655", "-3.765"):
        jack = jack.replace(f"19.8 {side})", f"17.02 {side})")
    (PRETTY / "RJ45_Wuerth_7499010121A_Edge.kicad_mod").write_text(jack)
    # The Dock's U3 stands between the header's pins and the board's edge: no silkscreen lines there, a dot beside pin 1 instead.
    son = "WSON-6_1.5x1.5mm_P0.5mm"
    text = (KICAD_FP / "Package_SON.pretty" / f"{son}.kicad_mod").read_text().replace(f'"{son}"', f'"{son}_Dot"', 1)
    parts = re.split(r"(?m)^(?=\t\(fp_(?:line|poly)$)", text)
    kept = [p for p in parts[:-1] if '(layer "F.SilkS")' not in p or p.startswith("(footprint")] + parts[-1:]
    if len(parts) - len(kept) != 3:
        raise ValueError("WSON-6 library silkscreen changed")
    dot = ('\t(fp_circle (center -1.2 -0.5) (end -1.1 -0.5) (stroke (width 0.1) (type solid)) (fill yes) (layer "F.SilkS") '
           '(uuid "6d1f3a52-0a5e-4f0b-9c1e-3f3f0f6f7a11"))\n')
    (PRETTY / f"{son}_Dot.kicad_mod").write_text("".join(kept[:-1]) + dot + kept[-1])
    (PRETTY / "PinHeader_XFCN_PZ254V-12-24P.kicad_mod").write_text(header())
    (PRETTY / "TI_RSE0008A.kicad_mod").write_text(ti_rse())
    (PRETTY / "TI_RPW0010A.kicad_mod").write_text(ti_rpw())
    (PRETTY / f"{DQA}.kicad_mod").write_text(uson10_dqa())
    subprocess.run(["kicad-cli", "fp", "upgrade", "--force", str(PRETTY)], check=True, stdout=subprocess.DEVNULL)

    # KiCad's upgrade creates random object IDs for generated drawings and pads.
    # Limit normalisation to our own generated footprints. Imported USB and RJ45
    # parts keep the IDs from their upstream libraries.
    for name in (CONTACT, FH34, SPEAKER, "PinHeader_XFCN_PZ254V-12-24P", "TI_RSE0008A", "TI_RPW0010A", DQA):
        path = PRETTY / f"{name}.kicad_mod"
        text = path.read_text()
        identifiers = re.findall(r'\(uuid "([0-9a-f-]{36})"\)', text)
        if not identifiers or len(identifiers)!=len(set(identifiers)):
            raise ValueError(f"Unexpected KiCad IDs in {path}")
        for index, identifier in enumerate(identifiers):
            new = uuid.uuid5(uuid.NAMESPACE_URL, f"maratus/lib/{name}/{index}")
            text = text.replace(identifier, str(new))
        path.write_text(text)


PRETTY = OUT.with_name("maratus.pretty")
CONTACT = "PinSocket_Kinghelm_KH-2.54FH-2X12P-H5.0"


def contact():
    """P1, the Core's rear socket: docs/reference/kinghelm_kh-2.54fh-2x12p-h5.0.pdf, 2 x 12 at 2.54 mm, body 30.98 x 5.0 mm,
    5.0 mm high, tails 0.60 x 0.25 mm and 3.0 mm long in 1.02 mm holes: 1.8 mm come out on the part side of a 1.2 mm board
    and are soldered there by hand. 1.6 mm pads: the USB-C data pair passes between two of them.
    Pads numbered: row a at -y, pad 1 at -x (on the back: right, seen from the front); a1 is square."""
    text = lambda prop, value, y, layer: (
        f'\t(property "{prop}" "{value}" (at 0 {y:g} 0) (layer "{layer}") '
        f'(effects (font (size 1 1) (thickness 0.15))))\n')
    pads = "".join(f'\t(pad "{row}{i + 1}" thru_hole {"rect" if row + str(i) == "a0" else "circle"} (at {2.54 * (i - 5.5):g} {y:g}) '
                   f'(size 1.6 1.6) (drill 1.02) (layers "*.Cu" "*.Mask"))\n' for row, y in (("a", -1.27), ("b", 1.27)) for i in range(12))
    line = lambda x, y, layer, w: (f'\t(fp_rect (start {-x:g} {-y:g}) (end {x:g} {y:g}) '
                                   f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')
    return (f'(footprint "{CONTACT}" (version 20241229) (generator "maratus_tools") (layer "F.Cu")\n'
            '\t(descr "Kinghelm KH-2.54FH-2X12P-H5.0 pin socket, 2 x 12 at 2.54 mm, 5.0 mm high")\n'
            + text("Reference", "REF**", -3.6, "F.SilkS") + text("Value", CONTACT, 3.6, "F.Fab")
            + '\t(attr through_hole exclude_from_pos_files)\n'
            + line(15.75, 2.8, "F.CrtYd", 0.05) + line(15.49, 2.5, "F.Fab", 0.1) + line(15.6, 2.65, "F.SilkS", 0.12)
            + '\t(fp_text user "1" (at -16.4 -1.27 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            + pads + ")\n")


SPEAKER = "Speaker_FUET_FS-1340_13x13mm"


def speaker():
    """LS701. Body and terminals: docs/reference/fuet_fs-1340.pdf p.6 (sheet 5/6), 13 x 13 x 4.0 mm. FUET prints no land pattern; the lands
    are those of cms-131304-smt-tr.pdf p.2, a speaker with the same body and terminals: 1.8 x 3.2 mm at 11.4 x 8.7 mm, seen
    from above, contacts at the top, + at the right. 1 is +, 2 is -, 3 (GND) and 4 (others) only hold. The four slots
    (1.6 x 2.4 mm) lie under the four holes in the speaker's underside, at 4.4 x 4.3 mm from its middle by scale, taken for the
    vents of its back: the air goes through them into the chamber under the board."""
    rect = lambda x, y, layer, w: (f'(fp_rect (start {-x:g} {-y:g}) (end {x:g} {y:g}) (stroke (width {w}) (type solid)) '
                                   f'(fill no) (layer "{layer}"))\n')
    lands = ((1, 5.7, -4.35), (2, -5.7, -4.35), (3, -5.7, 4.35), (4, 5.7, 4.35))
    return (f'(footprint "{SPEAKER}" (version 20241229) (generator "maratus_tools") (layer "F.Cu")\n'
            '(attr smd)\n'
            '(property "Reference" "REF**" (at 0 -0.6) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
            f'(property "Value" "{SPEAKER}" (at 0 0.9) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))\n'
            + rect(6.5, 6.5, "F.Fab", 0.1) + rect(6.85, 6.75, "F.CrtYd", 0.05)
            + '(fp_text user "+" (at 7.6 -6.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            + "".join(f'(pad "{n}" smd rect (at {x:g} {y:g}) (size 1.8 3.2) (layers "F.Cu" "F.Mask" "F.Paste"))\n' for n, x, y in lands)
            + "".join(f'(pad "" np_thru_hole oval (at {x:g} {y:g}) (size 1.6 2.4) (drill oval 1.6 2.4) (layers "*.Cu" "*.Mask"))\n'
                      for x in (-3.7, 3.7) for y in (-4.4, 4.4)) + ")\n")


FH34 = "Hirose_FH34SRJ-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal"


def fh34srj20():
    """J2, the panel connector: Hirose FH34SRJ-20S-0.5SH(50), 20 contacts at 0.5 mm, top and bottom contact, 1.0 mm
    high, back-flip actuator. docs/reference/hirose_fh34.pdf (FH34 series, Mar 2021): p.3 connector dimensions
    (20 contacts: A 12, B 9.5, C 10.57, D 11.38; side view 3.8 deep), p.5 recommended PCB pattern: contacts
    0.3 x 0.8 mm at 0.5 mm, B = 9.5; mounting pads 0.4 x 0.8 mm with E = 11.1 inside and F = 11.9 outside, their far
    edge 3.3 mm from the contacts' near edge; 0.10 mm stencil, 0.25 x 0.65 mm lead apertures flush at y=-0.4.
    Origin at the middle of the contact row; the contacts at the rear (-y here is behind the leads, where the
    actuator is), the opening at +y. Contact No.1 at +x, as p.5 draws it seen from above with the opening down.
    Body outline (F.Fab) from p.5's underside image: 0.4 mm behind the contacts' rear edge to 3.43 mm in front of it."""
    text = lambda prop, value, y, layer: (
        f'\t(property "{prop}" "{value}" (at 0 {y:g} 0) (layer "{layer}") '
        f'(effects (font (size 0.8 0.8) (thickness 0.12))))\n')
    pads = "".join(
        f'\t(pad "{n}" smd roundrect (at {4.75 - 0.5 * (n - 1):g} 0) (size 0.3 0.8) (layers "F.Cu" "F.Mask") '
        f'(roundrect_rratio 0.25))\n'
        f'\t(pad "" smd rect (at {4.75 - 0.5 * (n - 1):g} -0.075) (size 0.25 0.65) (layers "F.Paste"))\n'
        for n in range(1, 21))
    pads += "".join(f'\t(pad "MP" smd roundrect (at {x:g} 2.5) (size 0.4 0.8) (layers "F.Cu" "F.Paste" "F.Mask") '
                    f'(roundrect_rratio 0.25))\n' for x in (-5.75, 5.75))
    line = lambda x0, y0, x1, y1, layer, w: (f'\t(fp_rect (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) '
                                             f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')
    return (f'(footprint "{FH34}" (version 20241229) (generator "maratus_tools") (layer "F.Cu")\n'
            '\t(descr "Hirose FH34SRJ-20S-0.5SH(50), 20 contacts, 0.5 mm pitch, top and bottom contact, back-flip '
            'actuator, 1.0 mm high. Pattern from Hirose FH34 series datasheet p.5")\n'
            + text("Reference", "REF**", -1.8, "F.SilkS") + text("Value", FH34, 4.6, "F.Fab")
            + '\t(attr smd)\n'
            + line(-6.25, -1.05, 6.25, 3.3, "F.CrtYd", 0.05)
            + line(-6.0, -0.8, 6.0, 3.03, "F.Fab", 0.1)
            + '\t(fp_line (start 4.75 -0.95) (end 4.75 -1.25) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))\n'
            + pads + ")\n")


DQA = "Texas_DQA0010A_USON-10_2.5x1.0mm_P0.5mm"


def uson10_dqa():
    """TI's USON-10 DQA package of the ESD arrays TPD4E02B04DQA (D604, D605) and TPD4E05U06DQA (D501, D602, D603), drawn
    to TI's land pattern. KiCad's USON-10_2.5x1.0mm_P0.5mm has 0.30 x 0.55 mm pads in columns 0.77 mm apart;
    TI's has narrower pads and wider ones at the two ground pins, which leaves room for a via in pads 3 and 8.
    docs/reference/tpd4e02b04.pdf p.24 (DQA0010A example board layout): 10 pads 0.565 x 0.2 mm, pins 3 and 8 0.565 x 0.4,
    pitch 0.5, columns 0.835 mm apart (centre to centre), R0.05 corners, solder mask not defined by it (opening at most
    0.07 mm all round: left to the board's setting). p.25 (stencil): apertures as the pads, 0.565 x 0.36 at pins 3 and 8
    (90 %); KiCad's paste margin shrinks both sides, so -0.02 mm gives 0.525 x 0.36 there. p.23 (outline): body
    0.9-1.1 x 2.4-2.6 mm, 0.55 mm high at most. docs/reference/tpd4e05u06.pdf p.29 draws the same DQA0010A land pattern
    for the TPD4E05U06 (its p.32 DQA0010B variant joins pads 3 and 8; both are ground, so this pattern takes it too).
    Same orientation and pad numbers as KiCad's footprint: pins 1-5 down the left column, 10-6 down the right one, so pin
    n faces pin 11 - n (the flow-through pairs 1/10, 2/9, 4/7, 5/6). Courtyard 0.25 mm round pads and nominal body.
    3D model: KiCad's model of the same package."""
    text = lambda prop, value, y, layer: (
        f'\t(property "{prop}" "{value}" (at 0 {y:g} 0) (layer "{layer}") '
        f'(effects (font (size 0.5 0.5) (thickness 0.08))))\n')
    pads = ""
    for n in range(1, 11):
        x, y = (-0.4175, -1.0 + 0.5 * (n - 1)) if n <= 5 else (0.4175, 1.0 - 0.5 * (n - 6))
        h = 0.4 if n in (3, 8) else 0.2
        pads += (f'\t(pad "{n}" smd roundrect (at {x:g} {y:g}) (size 0.565 {h:g}) (layers "F.Cu" "F.Paste" "F.Mask") '
                 f'(roundrect_rratio {0.05 / h:g}){" (solder_paste_margin -0.02)" if h == 0.4 else ""})\n')
    line = lambda x0, y0, x1, y1, layer, w: (f'\t(fp_line (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) '
                                             f'(stroke (width {w}) (type solid)) (layer "{layer}"))\n')
    rect = lambda x0, y0, x1, y1, layer, w: (f'\t(fp_rect (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) '
                                             f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')
    fab = (line(-0.25, -1.25, 0.5, -1.25, "F.Fab", 0.1) + line(0.5, -1.25, 0.5, 1.25, "F.Fab", 0.1)
           + line(0.5, 1.25, -0.5, 1.25, "F.Fab", 0.1) + line(-0.5, 1.25, -0.5, -1.0, "F.Fab", 0.1)
           + line(-0.5, -1.0, -0.25, -1.25, "F.Fab", 0.1))
    silk = (line(-0.29, -1.41, 0.5, -1.41, "F.SilkS", 0.12) + line(-0.5, 1.41, 0.5, 1.41, "F.SilkS", 0.12)
            + '\t(fp_poly (pts (xy -0.62 -1.41) (xy -0.9 -1.41) (xy -0.62 -1.69) (xy -0.62 -1.41)) '
              '(stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS"))\n')
    return (f'(footprint "{DQA}" (version 20241229) (generator "maratus_tools") (layer "F.Cu")\n'
            '\t(descr "TI USON-10 DQA (DQA0010A), 2.5 x 1.0 mm, 0.5 mm pitch, TI land pattern: tpd4e02b04.pdf p.24-25, '
            'tpd4e05u06.pdf p.29. TPD4E02B04DQA, TPD4E05U06DQA")\n'
            + text("Reference", "REF**", -2.0, "F.SilkS") + text("Value", DQA, 2.0, "F.Fab")
            + '\t(attr smd)\n'
            + rect(-0.95, -1.5, 0.95, 1.5, "F.CrtYd", 0.05) + fab + silk + pads
            + '\t(model "${KICAD10_3DMODEL_DIR}/Package_SON.3dshapes/USON-10_2.5x1.0mm_P0.5mm.step"\n'
              '\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n'
            + ")\n")

def ti_rse():
    """TI TS3USB31E RSE0008A, land pattern and stencil examples, mm."""
    pads = [(-.675, -.5, .55, .25), (-.675, 0, .55, .20), (-.675, .5, .55, .25),
            (0, .65, .30, .60), (.675, .5, .55, .25), (.675, 0, .55, .20),
            (.675, -.5, .55, .25), (0, -.65, .30, .60)]
    return ('(footprint "TI_RSE0008A" (version 20241229) (generator "maratus_tools") (layer "F.Cu") (attr smd)\n'
            '(property "Reference" "REF**" (at 0 -1.8) (layer "F.Fab") (effects (font (size 0.6 0.6))))\n'
            '(property "Value" "TI_RSE0008A" (at 0 1.8) (layer "F.Fab") (effects (font (size 0.6 0.6))))\n'
            '(fp_rect (start -1.15 -1.15) (end 1.15 1.15) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
            '(fp_rect (start -.75 -.75) (end .75 .75) (stroke (width .08) (type solid)) (fill no) (layer "F.Fab"))\n'
            '(fp_line (start -.75 -.28) (end -.28 -.75) (stroke (width .08) (type solid)) (layer "F.Fab"))\n'
            + "".join(f'(pad "{i}" smd roundrect (at {x} {y}) (size {w} {h}) '
                      f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio {0.05/min(w,h):.6f}))\n'
                      for i, (x, y, w, h) in enumerate(pads, 1)) + ")\n")

def ti_rpw():
    """TI TPS25947 RPW0010A: docs/reference/tps25947.pdf p.72 outline (2 x 2 x 1 mm), p.73 land pattern, p.74 stencil (4225183/A).
    The corner lands are L-shaped, 5 (IN) and 6 (OUT) run through the middle. Paste as TI's stencil: 82 % on 5 and 6, 93 % on the corners.
    3D model: another 2 x 2 mm package of TI with ten pins, KiCad has none of this one."""
    out = ""
    smd = lambda n, x, y, w, h, layers: (f'(pad "{n}" smd roundrect (at {x:g} {y:g}) (size {w:g} {h:g}) (layers {layers}) '
                                         f'(roundrect_rratio {0.05/min(w, h):.6f}))\n')
    copper, paste = '"F.Cu" "F.Mask"', '"F.Paste"'
    for n, sx, sy in ((1, -1, -1), (4, -1, 1), (7, 1, 1), (10, 1, -1)):
        # The arm to the side is 0.6 x 0.3 mm, the arm to the end 0.25 x 0.65 mm; both share the inner corner.
        corner = [(1.2, .55), (.6, .55), (.6, 1.2), (.85, 1.2), (.85, .85), (1.2, .85)]
        pts = " ".join(f"(xy {sx*(x-.9):g} {sy*(y-.7):g})" for x, y in corner)
        out += (f'(pad "{n}" smd custom (at {sx*.9:g} {sy*.7:g}) (size 0.3 0.3) (layers {copper}) (options (clearance outline) (anchor rect))\n'
                f'  (primitives (gr_poly (pts {pts}) (width 0) (fill yes))))\n')
        out += smd("", sx*.9, sy*.6875, .6, .275, paste) + smd("", sx*.7125, sy*1.0125, .225, .375, paste)
    for n, x, y in ((2, -.9, -.225), (3, -.9, .225), (8, .9, .225), (9, .9, -.225)):
        out += smd(n, x, y, .6, .25, copper + " " + paste)
    for n, x in ((5, -.25), (6, .25)):
        out += smd(n, x, 0, .3, 2.4, copper) + smd("", x, -.63, .28, 1.06, paste) + smd("", x, .63, .28, 1.06, paste)
    line = lambda x0, y0, x1, y1, layer, w: (f'(fp_line (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width {w}) (type solid)) (layer "{layer}"))\n')
    return _dock_fp("TI_RPW0010A",
                    '(fp_rect (start -1.45 -1.45) (end 1.45 1.45) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
                    '(fp_rect (start -1 -1) (end 1 1) (stroke (width 0.08) (type solid)) (fill no) (layer "F.Fab"))\n'
                    + line(-1, -.5, -.5, -1, "F.Fab", .08)
                    + '(fp_circle (center -1.3 -1.3) (end -1.2 -1.3) (stroke (width 0.1) (type solid)) (fill yes) (layer "F.SilkS"))\n'
                    + out + '(model "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/Texas_RUN0010A_WQFN-10_2x2mm_P0.5mm.step"\n'
                            '  (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')


def _dock_fp(name, pattern):
    return (f'(footprint "{name}" (version 20241229) (generator "maratus_tools") (layer "F.Cu") (attr smd)\n'
            '(property "Reference" "REF**" (at 0 -1.8) (layer "F.Fab") (effects (font (size 0.6 0.6))))\n'
            f'(property "Value" "{name}" (at 0 1.8) (layer "F.Fab") (effects (font (size 0.6 0.6))))\n'
            + pattern + ')\n')


def header():
    """The Dock's pin header: docs/reference/xfcn_pz254v-12-24p.pdf, 2 x 12 at 2.54 mm, insulator 30.48 x 5.0 x 2.5 mm, pins
    0.64 mm square in 1.02 mm holes, 6.0 mm above the insulator. Contacts named as on the Core's P1: row a at -y, 1 at +x.
    1.5 mm pads, so that each 5 V branch passes between two of them."""
    pads = "".join(f'  (pad "{row}{i + 1}" thru_hole {"rect" if row + str(i) == "a0" else "circle"} (at {2.54 * (5.5 - i):g} {y:g}) '
                   f'(size 1.5 1.5) (drill 1.02) (layers "*.Cu" "*.Mask"))\n' for row, y in (("a", -1.27), ("b", 1.27)) for i in range(12))
    box = lambda x, y, layer, w: (f'  (fp_rect (start {-x:g} {-y:g}) (end {x:g} {y:g}) (stroke (width {w}) (type solid)) '
                                  f'(fill no) (layer "{layer}"))\n')
    return _dock_fp("PinHeader_XFCN_PZ254V-12-24P", box(15.5, 2.75, "F.CrtYd", 0.05) + box(15.24, 2.5, "F.Fab", 0.1)
                    + pads).replace("(attr smd)", "(attr through_hole)")


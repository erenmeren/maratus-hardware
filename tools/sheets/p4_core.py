"""p4-core: ESP32-P4NRW32X, core DCDC, crystal, flash, decoupling, straps, test pads.

U1 pad nets come from hardware/inputs/maratus-core-gpio-map.csv.
Reference circuit: docs/reference/SCH_ESP32-P4X_FUNCTION_EV_BOARD_V1.7_20260203.pdf ("EV", pages 2-3),
esp-hardware-design-guidelines-en-master-esp32p4.pdf ("HDG"), esp32-p4_datasheet_en.pdf ("DS").
Page numbers are PDF page indexes. Deliberate differences from the EV board are marked "differs".
Decoupling since 2026-12-14 (replan round, out/replan/maps/pdn.md section D and its conclusion): 39 capacitors at U1,
each row nearest first; Samsung parts and JLCPCB numbers in hardware/inputs/jlcpcb-parts.csv.
"""
import csv

from sch import ROOT, C0402, C0603, C0805

# GPIO54 (pad 98) has been open since 2026-12-14: its test pad's via stood 0.10 mm from the 40 MHz crystal's pin 99.
# LIGHT_DATA (GPIO33, the light line's data to `misc`) keeps the test pad it had as a spare, TP219.
SPARE = ("TP_GPIO1", "TP_GPIO20", "TP_GPIO21", "TP_GPIO22", "TP_GPIO26", "TP_GPIO27", "TP_GPIO32",
         "LIGHT_DATA", "TP_GPIO53")
FLASH = {"FLASH_CS": "1", "FLASH_Q": "2", "FLASH_WP": "3", "FLASH_D": "5", "FLASH_CK": "6", "FLASH_HOLD": "7"}
# Decoupling parts (value text, footprint); the part numbers behind the value texts are in jlcpcb-parts.csv
C1U, C100N, C10N = ("1uF", C0402), ("100nF", C0402), ("10nF", C0402)     # CL05A105KA5NQNC, CL05B104KO5NNNC, CL05B103KB5NNNC
C4U7 = ("4.7uF 6.3V", C0402)    # CL05A475MP5NRNC (10 V X5R): one at each VDD_HP pin
C4U7B = ("4.7uF 6.3V", C0603)   # CL10A475KO8NNNC
C10U = ("10uF 6.3V", C0603)     # CL10A106KP8NNNC


def build(s):
    with open(ROOT / "hardware" / "inputs" / "maratus-core-gpio-map.csv", newline="") as f:
        pads = {r[0]: r[2] for r in list(csv.reader(f))[1:]}
    # Taken off on 2026-12-14 (replan round): C207 (10 uF of VDD_HP pad 26, its job to C203 and the pins' 4.7 uF),
    # R203 (0R from 3V3 to VDD_USBPHY: chip revision v3.x needs no link, HDG p.11), TP221 (TP_GPIO54, see SPARE),
    # TP211 (C5_WAKE: since R317 went, C5_WAKE is one net with the module-side test pad TP307 on it).
    s.retire("C207", "R203", "TP221", "TP211")

    s.group("U1 ESP32-P4NRW32X (chip revision v3.x) - pad nets from maratus-core-gpio-map.csv")
    s.part("U1", "maratus:ESP32-P4X", "ESP32-P4NRW32X", pads, "PCM_Espressif:ESP32-P4",
           src="Espressif P4X. VDD_ANA and VDD_BAT typed as power inputs per P4 datasheet.")

    s.group("Core DCDC U4 - 3V3 to VDD_HP, feedback trimmed by the chip through FB_DCDC")
    s.part("U4", "Regulator_Switching:TLV62569DBV", "TLV62569DBVR", {
        "VIN": "3V3", "EN": "EN_DCDC", "GND": "GND", "SW": "VDD_HP_SW", "FB": "FB_DCDC",
    }, "Package_TO_SOT_SMD:SOT-23-5", src="EV p.2 U7: 4 VIN, 1 EN = EN_DCDC, 3 SW, 5 FB = FB_DCDC")
    s.part("L201", "Device:L", "2.2uH WPN252010U2R2MT", {"1": "VDD_HP_SW", "2": "VDD_HP"},
           "Inductor_SMD:L_1008_2520Metric", src="EV p.2 L1 and EV BOM (Sunlord, 2520)")
    s.R("499k 1%", "VDD_HP", "FB_DCDC", src="EV p.2 R128: DCDC output to FB node")
    s.C("22pF", "VDD_HP", "FB_DCDC", src="EV p.2 C53: in parallel with R128")
    s.R("499k 1%", "FB_DCDC", "GND", src="EV p.2 R138: FB node to GND")
    s.C("4.7uF 6.3V", "3V3", fp=C0603, src="EV p.2 C54 at U7 VIN (EV 0R link R127 not fitted here: differs)")
    s.C("22uF 25V", "VDD_HP", fp=C0805, src="EV p.2 C61 at the DCDC output")
    s.flag("VDD_HP")
    s.tp("VDD_HP")

    # One row per supply pad, its capacitors nearest first (out/replan/maps/pdn.md section D with its CORRECTION lines
    # and conclusion, 2026-12-14). Every capacitor's src begins "<pin name> pad N:", which tools/pcb.py decoupling()
    # reads to put it at that pad of U1. References are fixed: a capacitor that stays keeps its number also when its
    # value changes; the new ones are C244 to C251. Espressif's values stay on the rails of the P4's own LDOs
    # (VDD_FLASH, VDD_PSRAM, VDD_MIPI, VDDO_4: HDG p.11-12). "differs" marks a departure from the EV board or the HDG.
    PDN = "pdn.md D"
    io = "Espressif P4 HDG supply bypass, 100 nF"
    hp = (f"4.7 uF at the pin, then Espressif's 100 nF, before the pin's via to the VDD_HP area; C207 (10 uF) gone "
          f"({PDN}, variant A9b): differs")
    s.group("Decoupling - one row per supply pad, nearest first (out/replan/maps/pdn.md section D, 2026-12-14)")
    for net, name, pad, caps in (
            ("3V3", "VDD_LP", 9, (("C205", C100N, f"EV C83 0.1 uF; {io}"), ("C204", C10U, "EV C87; HDG p.24"))),
            ("3V3", "VDD_IO_0", 21, (("C206", C100N, f"EV C88 0.1 uF; {io}"),)),
            ("VDD_HP", "VDD_HP_0", 26, (("C244", C4U7, hp), ("C208", C100N, "EV C86"))),
            ("VDD_FLASH", "VDD_FLASH_IO", 30, (("C209", C1U, "EV C20; HDG p.11"), ("C210", C100N, "EV C25; HDG p.11"))),
            ("VDD_MIPI", "VDD_MIPI_DPHY", 41, (("C213", C1U, f"EV C91; HDG p.11 values, the 1 uF nearest ({PDN})"),
                                                ("C212", C100N, "EV C92"), ("C211", C10N, "EV C93"))),
            ("3V3", "VDD_USBPHY", 51, (("C214", C10N, "EV C100; HDG p.11; on 3V3 directly since the 0R link R203 "
                                                      "went (chip revision v3.x, HDG p.11): differs"),
                                        ("C215", C100N, "EV C99"), ("C216", C4U7B, "EV C98"))),
            ("VDD_HP", "VDD_HP_1", 54, (("C245", C4U7, f"v3.x core supply; {hp}"),
                                        ("C217", C100N, "EV C118; EV 0R link R232 not fitted: differs"))),
            ("VDD_PSRAM", "VDD_PSRAM_0", 59, (("C218", C1U, "EV C104; HDG p.11"), ("C219", C100N, "EV C105; HDG p.11"))),
            ("PHY_3V3", "VDD_IO_4", 62, (("C220", C100N, f"EV C97 0.1 uF; {io}"),)),
            ("VDD_PSRAM", "VDD_PSRAM_1", 67, (("C246", C1U, f"HDG p.11 pair at this pin too ({PDN}); EV shares the "
                                                             "pad 59 pair: differs"), ("C221", C100N, "HDG p.11"))),
            ("VDD_FLASH", "VDDO_FLASH", 71, (("C222", C1U, "EV C56; HDG p.12"),)),
            ("VDD_PSRAM", "VDDO_PSRAM", 72, (("C223", C1U, "EV C50; HDG p.12"),)),
            ("VDD_MIPI", "VDDO_3", 73, (("C224", C1U, "EV C55; HDG p.12"),)),
            ("VDDO_4", "VDDO_4", 74, (("C225", C1U, "EV C51; HDG p.12. Unused LDO output"),)),
            ("3V3", "VDD_LDO", 75, (("C247", C1U, f"100 mOhm to 50 MHz needs 1 uF, 100 nF and 10 uF here ({PDN} "
                                                  "CORRECTION): differs"), ("C226", C100N, "EV C103; HDG p.12"),
                                    ("C248", C10U, "HDG p.24: 10 uF close to VDD_LDO"))),
            ("VDD_HP", "VDD_HP_2", 76, (("C249", C4U7, hp), ("C227", C100N, "EV C89"))),
            ("3V3", "VDD_DCDCC", 77, (("C250", C1U, f"as pad 75 ({PDN} CORRECTION): differs"),
                                      ("C229", C100N, "EV C96; HDG p.12"), ("C228", C10U, "EV C95; HDG p.24"))),
            ("3V3", "VDD_IO_5", 85, (("C230", C100N, f"SDIO domain on 3V3, EV feeds it from VDDO_4: differs; {io}"),)),
            ("VDD_HP", "VDD_HP_3", 91, (("C251", C4U7, hp), ("C231", C100N, "EV C94"))),
            ("PHY_3V3", "VDD_IO_6", 96, (("C232", C100N, f"EV C90 0.1 uF; {io}"),)),
            ("3V3", "VDD_ANA", 101, (("C233", C100N, f"EV C85 0.1 uF; {io}"),)),
            ("3V3", "VDD_BAT", 102, (("C235", C100N, f"must not float (design-spec 4); EV C84 0.1 uF; {io}"),
                                     ("C234", C10U, "EV C82; HDG p.11")))):
        for ref, (value, fp), why in caps:
            s.C(value, net, fp=fp, ref=ref, src=f"{name} pad {pad}: {why}", note=f"{name} pad {pad}")
    for net in ("VDD_FLASH", "VDD_PSRAM", "VDD_MIPI", "VDDO_4"):
        s.tp(net)

    # Load capacitors calculated on 2026-12-14 (out/replan/maps/crystals.md sections 6.2 and 9, conclusion):
    # C = 2 x (CL - 0.02 pF) - P, P = board stray + pin per pin; 24.5 pF ideal at an assumed 3 pF per P4 pin (NOT FOUND
    # in the data sheet). The EV board's 22 pF were copied until then. A starting point: the prototype measurement
    # (crystals.md section 10) decides; R204 / R205 are the place for a drive-limiting resistor (166 ohm first value).
    s.group("40 MHz crystal - load capacitors calculated (24 pF, out/replan/maps/crystals.md), a starting point for "
            "the prototype measurement")
    s.part("Y1", "Device:Crystal_GND24", "40MHz 10ppm CL15pF 3225", {"1": "XTAL_P_X", "3": "XTAL_N_X", "G": "GND"},
           "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
           src="EV p.2 Y2 and EV BOM (40 MHz, 15 pF, 10 ppm); HDG p.15. YXC XL2EL89CPI-111YLC-40M: CL 15 pF, ESR 40 ohm, "
               "C0 3 pF, 200 uW max (yxc_YSX321SL_series_lcsc_C5444549.pdf p.1). Load capacitors calculated "
               "(out/replan/maps/crystals.md), to be confirmed by measurement")
    s.R("0R", "XTAL_P", "XTAL_P_X", src="EV p.2 R67; HDG p.16 Fig. 8 R3")
    s.R("0R", "XTAL_N", "XTAL_N_X", fp="Resistor_SMD:R_0201_0603Metric", src="EV p.2 R70; HDG p.16 Fig. 8 R4")
    s.C("24pF", "XTAL_P_X", src="calculated, not copied: 2 x (15 - 0.02) - 5.44 = 24.5 pF ideal (crystals.md 6.2; "
                                "EV p.2 C28 has 22 pF); starting point, measure on the prototype")
    s.C("24pF", "XTAL_N_X", src="as C236 (EV p.2 C45 has 22 pF); starting point, measure on the prototype")

    s.group("SPI flash U3 - quad SPI on the dedicated FLASH_* pads, 0R series footprints")
    s.part("U3", "Memory_Flash:W25Q128JVS", "W25Q128JVSIQ", {
        **{pin: net + "_F" for net, pin in FLASH.items()}, "8": "VDD_FLASH", "4": "GND",
    }, "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm",
        src="W25Q128JV_RevF p.75-76 (SOIC-8 208 mil, QE=1); HDG p.15 Table 3: CK-CLK, CS-CS#, D-DI, Q-DO, WP-WP#, "
            "HOLD-HOLD#. EV fits GD25Q128ESIG: differs")
    for net in FLASH:
        s.R("0R", net, net + "_F", src="HDG p.15: 0R series footprints; EV p.3")
    s.R("10k", "VDD_FLASH", "FLASH_CS_F", src="EV p.3 R18; HDG p.15: pull-up on FLASH_CS")
    s.C("100nF", "VDD_FLASH", src="EV p.3 C16; HDG p.15")

    s.group("Reset, strapping pins and factory test pads")
    s.R("10k", "3V3", "P4_EN", src="HDG p.14: R = 10k, C = 1 uF on CHIP_PU. EV fits 0.1 uF: differs")
    s.C("1uF", "P4_EN")
    s.tp("P4_EN")
    s.R("10k", "PHY_3V3", "RMII_TXD1", src="GPIO35 BOOT: HDG p.18 pull-up, no capacitor; EV p.3")
    s.tp("RMII_TXD1")
    s.R("10k", "PHY_3V3", "TP_GPIO36", src="GPIO36 floats by default and must be 1 for download boot: DS p.36-37 "
                                       "Tables 3-1, 3-3; EV p.3. The gpio map lists a test pad only: differs")
    s.tp("TP_GPIO36")
    # C5_WAKE (GPIO0) has its test pad on the wifi sheet (TP307, module side) since 2026-12-14
    for net in ("UART0_TXD", "UART0_RXD") + SPARE:
        s.tp(net)

    s.group("MIPI reference resistors and ADC input filters")
    s.R("4.02k 1%", "DSI_REXT", "GND", src="EV p.2; design-spec 4")
    s.R("4.02k 1%", "CSI_REXT", "GND", src="P4 EV board and HDG MIPI reference, fitted even with CSI idle")
    for net in ("ACC_ID_ADC", "VSYS_SENSE", "USBC_CC1_SENSE", "USBC_CC2_SENSE"):
        s.C("100nF", net, src="design-spec 4: 0.1 uF at each ADC pin")

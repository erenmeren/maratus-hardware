"""ethernet: IP101GRI PHY in RMII mode, 25 MHz crystal, PHY drives the 50 MHz reference, MDI ESD array.

Reference circuit: SCH_ESP32-P4X_FUNCTION_EV_BOARD_V1.7_20260203.pdf p.5 ("EV"). Datasheet:
IP101G_preliminary_datasheet_lcsc.pdf ("DS", a 2012 preliminary copy). Waveshare schematic p.1 ("WS").
Differences from EV: no RJ45, transformer or LEDs on the Core. The four MDI lines leave through the
rear pads; the accessory holds the transformer and its centre-tap capacitors (DS p.7 and p.55: centre
taps to decoupling capacitors, not to any supply). PHY address 1.
The PHY runs from U17, the 25 MHz crystal has a CL of 20 pF with calculated load
capacitors (out/replan/maps/crystals.md), and the MDI pairs have their first ESD stage at the rear contacts (D604, D605 on
the expansion sheet); D501 stays at the PHY as the second stage (out/replan/maps/eth-esd.md).
"""
from sch import NC, C0603, C0805

UP = ("PHY_COL", "PHY_CRS", "PHY_RXER", "PHY_AD0")
DQA = "maratus:Texas_DQA0010A_USON-10_2.5x1.0mm_P0.5mm"


def build(s):
    # Taken off on 2026-12-14 (out/replan/maps/blocks.md section 6): R501 (0R 3V3 to PHY_3V3, no function), R503 (0R at
    # the crystal amplifier's input X1), R505 (10M across the crystal, not fitted), R507 (0R at the clock input).
    s.retire("R501", "R503", "R505", "R507")
    s.group("U7 IP101GRI - RMII, PHY address 1, held in reset by default")
    s.part("U7", "maratus:IP101GRI", "IP101GRI", {
        "RESET_N": "ETH_PHY_RST_N", "MDC": "ETH_MDC", "MDIO": "ETH_MDIO",
        "TXEN": "RMII_TX_EN", "TXD0": "RMII_TXD0", "TXD1": "RMII_TXD1", "TXD2": NC, "TXD3": NC,
        "TXER/FXSD": "PHY_TXER", "TXCLK/50M_CLKI": "RMII_REF_CLK", "RXCLK/50M_CLKO": "PHY_CLKO",
        "RXDV/CRS_DV/FX_HEN": "PHY_CRS_DV", "RXD0": "PHY_RXD0", "RXD1": "PHY_RXD1", "RXD2": NC, "RXD3": NC,
        "RXER/INTR_32": "PHY_RXER", "CRS/LEDMOD": "PHY_CRS", "COL/RMII": "PHY_COL",
        "MDI_TP": "ETH_TX_P", "MDI_TN": "ETH_TX_N", "MDI_RP": "ETH_RX_P", "MDI_RN": "ETH_RX_N",
        "X1": "PHY_XI", "X2": "PHY_X2", "ISET": "PHY_ISET", "REGOUT": "PHY_REGOUT",
        "LED0/PHY_AD0": "PHY_AD0", "LED3/PHY_AD3": "PHY_AD3", "TEST_ON": NC,
        "AVDD33": "PHY_3V3", "VDDIO": "PHY_3V3", "GND": "GND",
    }, "Package_DFN_QFN:QFN-32-1EP_4x4mm_P0.4mm_EP2.65x2.65mm",
        src="DS p.10 pin diagram, p.16-18 pin table; EV p.5 U8. Pins 6, 7, 15, 16, 24 open as on EV")

    s.group("U7 IP101GRI - Supply on PHY_3V3, decoupling, internal regulator output, bias resistor")
    for value in ("100nF", "10uF 6.3V", "100nF", "10uF 6.3V"):
        s.C(value, "PHY_3V3", fp=C0603 if value.startswith("10uF") else "Capacitor_SMD:C_0402_1005Metric",
            src="EV p.5 C112, C114, C109, C108")
    s.C("10uF 6.3V", "PHY_REGOUT", fp=C0603, src="EV p.5 C113; DS p.7: REGOUT is for internal use only")
    s.C("100nF", "PHY_REGOUT", src="EV p.5 C111")
    s.R("6.19k 1%", "PHY_ISET", "GND", src="EV p.5 R165; DS p.18")

    # CL 20 pF as IC Plus names it (DS p.57 Table 13). Load capacitors calculated on 2026-12-14 (crystals.md sections 7.4
    # and 9, conclusion): 2 x (20 - 0.02) - 5.61 = 34.35 pF ideal at an assumed 3 pF per PHY pin (NOT FOUND) with R503
    # and R505 in place, 34.76 pF without them (crystals.md 7.4 CORRECTION; both went on 2026-12-14); 33 pF is the
    # starting value (36 pF the other candidate). The start-up margin test on the prototype is a gate (crystals.md
    # section 10): the fallback is the 10 pF crystal of before with 15 pF on the same pads.
    s.group("U7 IP101GRI - 25 MHz crystal, CL 20 pF; load capacitors calculated (33 pF, out/replan/maps/crystals.md), "
            "a starting point for the prototype measurement")
    s.part("Y2", "Device:Crystal_GND24", "25MHz 10ppm CL20pF 3225", {"1": "PHY_XI", "3": "PHY_XO", "G": "GND"},
           "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
           src="YXC XL2EL89CSI-111YLC-25M: yxc_XL2EL89CSI-111YLC-25M.pdf p.3 (25 MHz, +/-10 ppm, CL 20 pF, ESR 50 ohm, "
               "C0 2 pF; Top View Crystal Connection: pads 1 and 3 the crystal, 2 and 4 GND). DS p.57 Table 13: 20 pF. "
               "X1 (pin 2) joins the crystal directly since R503 went (crystals.md section 8). EV p.5 Y3 is a 10 pF "
               "crystal with 20 pF: differs")
    s.R("0R", "PHY_X2", "PHY_XO", src="EV p.5 R158. The place for a drive-limiting resistor on X2, the output (193 ohm "
                                      "first value, crystals.md 7.5)")
    s.C("33pF", "PHY_XI", src="calculated, not copied: 34.76 pF ideal without R503 and R505 (crystals.md 7.4 "
                              "CORRECTION; 34.35 pF with them; EV p.5 C68 has 20 pF); starting point, measure on the "
                              "prototype")
    s.C("33pF", "PHY_XO", src="as C507 (EV p.5 C64 has 20 pF); starting point, measure on the prototype")

    s.group("U7 IP101GRI - 50 MHz reference: PHY output to the P4 and back into the PHY; DNP link for a P4-driven clock")
    s.R("0R", "PHY_CLKO", "RMII_REF_CLK", src="EV p.5 R139: series resistor at the source (HDG p.23)")
    # pin 10 (TXCLK/50M_CLKI, DS p.16: 50 MHz in RMII mode) is on RMII_REF_CLK directly since R507 (EV p.5 R142) went
    s.R("0R", "ETH_REFCLK_ALT", "RMII_REF_CLK", dnp=True,
        src="design-spec 6: GPIO23 option if the crystal is dropped (then remove the PHY_CLKO link). Kept on "
            "2026-12-14: its pads are the place to read the 50 MHz without loading the crystal (crystals.md section 9)")

    s.group("U7 IP101GRI - RMII and SMI: 0R at the PHY outputs, MDIO pull-up, reset pull-down")
    for net in ("RXD0", "RXD1", "CRS_DV"):
        s.R("0R", "PHY_" + net, "RMII_" + net, src="EV p.5 R144, R143, R150")
    s.R("1.5k", "PHY_3V3", "ETH_MDIO", src="EV p.5 R163; design-spec 6")
    s.R("10k", "ETH_PHY_RST_N", "GND", src="assumption: keeps the PHY in reset until firmware releases it "
                                           "(design-spec 6). EV drives RESET_N directly, no pull: differs")

    s.group("U7 IP101GRI - Strap resistors: sampled at reset release (DS p.47, p.57: 5.1k)")
    for net, src in zip(UP, ("EV p.5 R149: COL/RMII = 1 selects RMII", "EV p.5 R155: CRS/LEDMOD = 1",
                             "EV p.5 R157: RXER/INTR_32 pull-up", "EV p.5 R141: PHY_AD0 = 1")):
        s.R("5.1k", "PHY_3V3", net, src=src)
    s.R("5.1k", "PHY_TXER", "GND", src="EV p.5 R169; DS p.16: TXER floats or goes to GND in RMII mode")
    s.R("5.1k", "PHY_AD3", "GND", src="EV p.5 R140: PHY_AD3 = 0, so the PHY address is 1")

    s.group("MDI ESD array D501 - second stage at the PHY (the first, D604 and D605, at the rear contacts); flow-through: "
            "pins 6, 7, 9 and 10 (NC inside) carry each line on; no termination parts (49.9 ohm is inside the PHY, DS p.1)")
    # Flow-through: each line enters at pin 1, 2, 4 or 5 and leaves at the pin opposite (10, 9, 7, 6), which TI leaves
    # unconnected inside for this (tpd4e05u06.pdf p.4 Table 4-2). Mapped by pin number.
    s.part("D501", "Power_Protection:TPD4E05U06DQA", "TPD4E05U06DQA", {
        "1": "ETH_TX_P", "10": "ETH_TX_P", "2": "ETH_TX_N", "9": "ETH_TX_N",
        "4": "ETH_RX_P", "7": "ETH_RX_P", "5": "ETH_RX_N", "6": "ETH_RX_N", "3": "GND", "8": "GND",
    }, DQA,
        src="second stage at the PHY (eth-esd.md section 7). tpd4e05u06.pdf p.4 Table 4-2 pins (1 D1+, 2 D1-, 4 D2+, "
            "5 D2-, 3 and 8 GND, 6, 7, 9, 10 NC for straight-through routing), p.7 stand-off 5.5 V, p.1 0.42-0.5 pF; "
            "land pattern p.29. WS p.1 uses RClamp0524PATCT in this position")

    s.group("U17 - local PHY supply from 5V_SYS, enabled by 3V3")
    s.part("U17", "maratus:TPS7A2033DBV", "TPS7A2033PDBVR", {
        "IN": "5V_SYS", "EN": "3V3", "OUT": "PHY_3V3", "GND": "GND", "NC": NC,
    }, "Package_TO_SOT_SMD:SOT-23-5", src="TI TPS7A20 Fig 4-4, section 5.5. DBV 3.3 V, independent of U13 output.")
    s.C("4.7uF 10V", "5V_SYS", fp=C0603, ref="C509", src="TPS7A20 §5.3 input bypass")
    s.C("22uF 25V", "PHY_3V3", fp=C0805, ref="C510",
        src="TPS7A20 §5.3 output bank. P4 HDG supply entry for IO4/6. Check effective C, ESR and startup.")
    s.tp("PHY_3V3", ref="TP501")
    s.tp("GND", ref="TP502")

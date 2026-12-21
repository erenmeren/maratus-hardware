"""power: USB-C input, rear-pad input, power mux, 3.3 V buck, V_ACC switch, reset supervisor.

Sources (docs/reference/): tps2121.pdf, tps62130.pdf, tps2553.pdf, tlv803e.pdf, GCT_USB4105_drawing.pdf,
smaj5.0a_vishay.pdf, coilcraft_xal4020.pdf,
design-spec.md section 3. Page numbers are PDF page indexes.
Since 2026-12-14 (replan round, out/replan/maps/buck.md section 5 and conclusion) the 3.3 V buck is a TPS62130RGTR,
U13: the TLV62569 that was U5 ran outside its data sheet on input voltage and output capacitance.
"""
from sch import NC, C0603, C0805

SMA = "Diode_SMD:D_SMA"


def build(s):
    # Taken off on 2026-12-14: U5 (TLV62569DBVR, now U13 TPS62130RGTR in another package), C107 (6.8 pF feed-forward,
    # inside the TPS62130), R109 (not fitted, the mux's XCOMP divider until 2026-11-30).
    s.retire("U5", "C107", "R109")
    s.group("USB-C input (J1) - VBUS to mux IN2, CC pull-downs and CC sense dividers")
    s.part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB4105-GF-A", {
        "VBUS": "VBUS", "GND": "GND", "SHIELD": "GND", "CC1": "USBC_CC1", "CC2": "USBC_CC2",
        "D+": "USBC_CONN_DP", "D-": "USBC_CONN_DN", "SBU1": NC, "SBU2": NC,
    }, "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
        src="GCT_USB4105_drawing.pdf p.1: pin table, ratings, ordering grid (GF = gold flash, A = tape and reel, 0.95 mm shell stakes)")
    s.R("5.1k", "USBC_CC1", "GND", src="design-spec 3: 5.1k Rd on each CC")
    s.R("5.1k", "USBC_CC2", "GND")
    # 100k + 100k: halves the CC voltage for the ADC and adds 200k in parallel with the 5.1k Rd (-2.5 %)
    s.R("100k", "USBC_CC1", "USBC_CC1_SENSE", src="assumption: divider ratio 1/2")
    s.R("100k", "USBC_CC1_SENSE", "GND")
    s.R("100k", "USBC_CC2", "USBC_CC2_SENSE")
    s.R("100k", "USBC_CC2_SENSE", "GND")
    s.part("D101", "Diode:SMAJ5.0CA", "SMAJ5.0CA", {"1": "VBUS", "2": "GND"}, SMA,
           src="smaj5.0a_vishay.pdf p.2: stand-off 5.0 V, breakdown 6.40-7.25 V, clamp 9.2 V at 43.5 A. Bidirectional so "
               "it cannot be fitted reversed. tps2121.pdf p.31-32: hot-plug needs a TVS at the input. Stand-off is "
               "below the 5.5 V USB-C maximum: leakage rises above 5.0 V")
    s.C("1uF 25V", "VBUS", fp=C0603)
    s.flag("VBUS")
    s.flag("GND")

    s.group("Rear-pad input - VIN to mux IN1 (priority)")
    s.part("D102", "Diode:SMAJ5.0CA", "SMAJ5.0CA", {"1": "VIN", "2": "GND"}, SMA, src="same as D101")
    s.C("1uF 25V", "VIN", fp=C0603)
    s.flag("VIN")

    s.group("Power mux U6 - XREF mode: IN1 (rear) has priority down to 4.0 V and takes over again above 4.6 V, fast switchover")
    s.part("U6", "maratus:TPS2121RUX", "TPS2121RUXR", {
        "IN1": "VIN", "IN2": "VBUS", "OUT": "5V_SYS", "GND": "GND", "PR1": "MUX_PR1", "CP2": "MUX_CP2",
        "OV1": "MUX_OV1", "OV2": "MUX_OV2", "ILM": "MUX_ILM", "SS": "MUX_SS", "ST": "PWR_SRC_ST",
    }, "Package_DFN_QFN:Texas_VQFN-HR-12_2x2.5mm_P0.5mm",
        src="tps2121.pdf p.4-5 pins, p.18 Table 9-3 modes, p.27-28 XREF example with hysteresis (Figure 10-12)")
    # PR1 = VIN x 4.99/(4.99+8.06) = 0.382 VIN against a fixed CP2 = 3V3 x 4.99/(4.99+5.1) = 1.64 V (the two
    # resistors at the end of this sheet). CP2 >= VREF enables fast switchover; IN1 is used while PR1 > CP2.
    # Until 2026-11-30 CP2 was 0.329 x VBUS through R109 (XCOMP, IN1 while VIN > 0.86 x VBUS): with both inputs live
    # the mux then handed the load back and forth (tools/check_transient.py T7, design-spec section 11 item 16).
    s.R("8.06k 1%", "VIN", "MUX_PR1", src="tps2121.pdf p.26 eq. 13: the divider on PR1")
    s.R("4.99k 1%", "MUX_PR1", "GND")
    s.R("4.99k 1%", "MUX_CP2", "GND")
    # OVLO = VREF x (1 + 22.6/4.99). Use 25 ppm/K precision parts for both channels.
    s.R("22.6k 0.1%", "VIN", "MUX_OV1", src="tps2121.pdf p.23 eq. 6, p.8 VREF 1.01/1.06/1.10 V")
    s.R("4.99k 0.1%", "MUX_OV1", "GND")
    s.R("22.6k 0.1%", "VBUS", "MUX_OV2")
    s.R("4.99k 0.1%", "MUX_OV2", "GND")
    # ILM = 65.2 / R^0.861 (R in kOhm) = 2.50 A typ at 44.2k, 2.0 A at least and 3.0 A at most (p.8). The budget
    # is 1.85 A with the accessory switch at its highest limit; 51.1k (1.7 A at least) was under it until 2026-11-30
    s.R("44.2k 1%", "MUX_ILM", "GND", src="tps2121.pdf p.13 eq. 2, p.8 the 44.2k row; tools/check_transient.py T5")
    s.C("1uF", "MUX_SS", src="tps2121.pdf p.13 Table 9-1: 88 V/s at 5 V; p.25 Figure 10-9 uses 1 uF")
    s.R("10k", "3V3", "PWR_SRC_ST", src="tps2121.pdf p.6: ST pull-up 6-20k. High = IN1 (rear pads) or off, low = USB-C")
    s.C("22uF 25V", "5V_SYS", fp=C0805)
    s.C("22uF 25V", "5V_SYS", fp=C0805)
    s.C("100nF", "5V_SYS")
    s.R("200k 1%", "5V_SYS", "VSYS_SENSE", src="assumption: ratio 1/3, 1.83 V at 5.5 V")
    s.R("100k 1%", "VSYS_SENSE", "GND")
    s.tp("5V_SYS")

    s.group("3.3 V buck U13 TPS62130 - 5V_SYS to 3V3, 3 A, FSW low (2.5 MHz nominal)")
    # The KiCad symbol names AVIN (10) and PVIN (11, 12) all VIN, and AGND (6), PGND (15, 16) and the exposed pad (17)
    # all GND, so they share 5V_SYS and GND here; the layout keeps C116 at pin 10 and the AGND parts at pin 6.
    s.part("U13", "Regulator_Switching:TPS62130", "TPS62130RGTR", {
        "VIN": "5V_SYS", "EN": "5V_SYS", "GND": "GND", "SW": "BUCK3V3_SW", "VOS": "3V3", "FB": "BUCK3V3_FB",
        "SS/TR": "BUCK3V3_SS", "FSW": "GND", "DEF": "GND", "PG": NC,
    }, "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias",
        src="tps62130.pdf p.3 Table 6-1 pins (SW 1-3, PG 4, FB 5, AGND 6, FSW 7, DEF 8, SS/TR 9, AVIN 10, PVIN 11-12, "
            "EN 13, VOS 14, PGND 15-16, exposed pad); p.4 VIN 3-17 V, 20 V absolute; p.10 DEF low = nominal output, PG "
            "unused open; p.11 FSW low = 2.5 MHz, mandatory at start; p.13 Figure 9-1; layout p.28-29; land pattern "
            "p.41. VOS by its own trace from the output capacitor")
    s.part("L101", "Device:L", "2.2uH XAL4020-222ME", {"1": "BUCK3V3_SW", "2": "3V3"},
           "Inductor_SMD:L_Coilcraft_XAL4020-XXX",
           src="tps62130.pdf p.14: 2.2 uH at FSW low and low input voltage; coilcraft_xal4020.pdf p.1: 38.7 mOhm max, "
               "5.6 A at 30 % drop")
    # VOUT = 0.8 V x (1 + 31.6/10.1) = 3.303 V nominal
    s.R("31.6k 0.1%", "3V3", "BUCK3V3_FB", src="tps62130.pdf p.14 eq. 6: VOUT = 0.8 V x (1 + R1/R2), R2 <= 400k")
    s.R("10.1k 0.1%", "BUCK3V3_FB", "GND")
    # no feed-forward capacitor: the TPS62130 has 25 pF inside (p.17); C107 (6.8 pF, for the TLV62569) went
    s.C("22uF 25V", "5V_SYS", fp=C0805, src="tps62130.pdf p.15: 10 uF sufficient at PVIN; p.13 Table 9-1 C1 10 uF 25 V. "
                                            "22 uF 0805 keeps about 10.7 uF at 5 V (tools/check_transient.py BIAS)")
    s.C("100nF", "5V_SYS")
    s.C("100nF", "5V_SYS", ref="C116", src="tps62130.pdf p.16: 0.1 uF from AVIN to AGND required. Belongs at pin 10 "
                                           "(AVIN) and pin 6 (AGND); the symbol joins AVIN to PVIN")
    s.C("3.3nF", "BUCK3V3_SS", ref="C117", src="tps62130.pdf p.13 Table 9-1 C5 3300 pF; p.16 eq. 10: tSS = CSS x "
                                               "1.25 V / ISS = 1.65 ms. To AGND (pin 6)")
    s.C("22uF 25V", "3V3", fp=C0805, src="tps62130.pdf p.15: 22 uF recommended; p.14 Table 9-2: 2.2 uH with 10 to "
                                         "200 uF nominal")
    s.C("100nF", "3V3")
    s.flag("3V3")
    s.tp("3V3")

    s.group("V_ACC switch U9 - 5V_SYS to the accessory pad, off by default")
    s.part("U9", "maratus:TPS2553DBV", "TPS2553DBVR", {
        "IN": "5V_SYS", "GND": "GND", "EN": "ACC_PWR_EN", "~{FAULT}": "ACC_PWR_FLT_N", "ILIM": "ACC_ILIM",
        "OUT": "V_ACC",
    }, "Package_TO_SOT_SMD:SOT-23-6", src="tps2553.pdf p.4 pins, p.3 Table 4-1 (active high, auto retry)")
    # IOS min/nom/max = 25230/R^1.016, 23950/R^0.977, 22980/R^0.94 mA = 524 / 577 / 638 mA at 45.3k
    s.R("45.3k 1%", "ACC_ILIM", "GND", src="tps2553.pdf p.16-17 eq. 1-3")
    s.R("100k", "ACC_PWR_EN", "GND", src="gpio map: off by default. tps2553.pdf p.6: EN has no internal pull")
    s.R("10k", "3V3", "ACC_PWR_FLT_N", src="gpio map: open-drain fault, 10k pull-up")
    s.C("100nF", "5V_SYS", src="tps2553.pdf p.4: 0.1 uF or more from IN to GND, close to the IC")
    s.C("10uF 10V", "V_ACC", fp=C0805, src="assumption; tps2553.pdf p.1 ESD rating needs external capacitance")
    s.C("100nF", "V_ACC")
    s.tp("V_ACC")
    s.tp("GND")     # ground for a probe or a programming jig (design-spec section 11 item 8)

    s.group("Reset supervisor U10 - holds P4_EN low until 3V3 is above 3.08 V nominal plus hysteresis, then 200 ms nominal")
    s.part("U10", "maratus:TLV803EA30DBZ", "TLV803EA30DBZR", {
        "VDD": "3V3", "GND": "GND", "~{RESET}": "SUP_RESET_N",
    }, "Package_TO_SOT_SMD:SOT-23", src="TI SLVSES2J Table 6-1 and ordering guide, 3.08 V open drain")
    # Open drain. R213 and C239 set the release time. Series resistance limits C239 discharge current.
    s.R("470R", "SUP_RESET_N", "P4_EN", src="470 ohm series into 10k pull-up")
    s.C("100nF", "3V3")

    # At the end of the sheet so that the parts above keep their numbers.
    s.group("Power mux U6 - reference and hysteresis (2026-11-30)")
    # With Rh from ST (10k to 3V3: high on IN1, low on IN2) to PR1, g = 1/8.06k + 1/4.99k:
    #   leaves IN1 below  VIN = 8.06k x (CP2 x (g + 1/49.2k) - 3V3/49.2k) = 4.02 V
    #   returns above     VIN = 8.06k x  CP2 x (g + 1/39.2k)              = 4.63 V   (both follow 3V3: +/-3.7 %)
    # 0.61 V between them: more than 1.85 A through a cable at the USB Type-C limit and the contacts (0.52 V).
    s.R("5.1k 1%", "3V3", "MUX_CP2", src="tps2121.pdf p.27-28: a fixed reference on CP2 (XREF); 3V3 is the reference here")
    s.R("39.2k 1%", "PWR_SRC_ST", "MUX_PR1", src="tps2121.pdf p.27 Figure 10-12: hysteresis resistor from ST to PR1; "
                                                 "value: tools/check_transient.py T7")

    s.group("J1 configuration channel protection")
    s.part("D103", "Power_Protection:TPD2E2U06DRL", "TPD2E2U06DRLR", {
        "1": NC, "2": NC, "3": "USBC_CC1", "4": "GND", "5": "USBC_CC2",
    }, "Package_TO_SOT_SMD:SOT-553", src="TI SLLSEG9C pin functions, DRL package")
    s.C("1uF", "VIN", ref="C118", src="U6 IN1 ceramic bypass on the input trace")

"""dock-base: the Dock's base board. USB-C input at 9 V behind an input switch, two converters to 5.1 V (Core and LEDs), RJ45 jack with magnetics, harness to the
contact board. All small parts are on the front.

Sources (docs/reference/): GCT_USB4105_drawing.pdf, smaj5.0a_vishay.pdf, husb238.pdf (Hynetek, Rev. 2.5, Chinese),
tps62933.pdf, tps25947.pdf, wurth_7499010121A.pdf p.1 (pins: 1 TD+, 2 CTD, 3 TD-, 4 RD+, 5 CRD, 6 RD-, 8 chassis side of the 1 nF / 2 kV
capacitor, 9-12 LEDs; 1:1 turns ratio), jst_ePH.pdf, IP101G_preliminary_datasheet_lcsc.pdf p.7 and p.55 (centre taps go to
capacitors, not to a supply).
The PHY sits in the Core; this board only carries the magnetics. No LED signals come over the rear socket, so the
jack's LEDs stay dark.
"""
from sch import NC, C0603, C0805

SMA = "Diode_SMD:D_SMA"


def build(s):
    s.group("USB-C power input - 9 V from a USB PD charger, no data")
    s.part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB4105-GF-A", {
        "VBUS": "VBUS_9V", "GND": "GND", "SHIELD": "GND", "CC1": "USBC_CC1", "CC2": "USBC_CC2",
        "D+": NC, "D-": NC, "SBU1": NC, "SBU2": NC,
    }, "maratus:USB4105_GF_A_R024", src="GCT_USB4105_drawing.pdf p.1")
    s.part("D1", "Diode:SMAJ22CA", "SMAJ22CA", {"1": "VBUS_9V", "2": "GND"}, SMA,
           src="smaj5.0a_vishay.pdf p.2: stand-off 22 V, breakdown 24.4 V: carries nothing even if the charger gives 20 V; U11 stands 28 V, U8 30 V")
    s.part("D2", "Power_Protection:TPD2E2U06DRL", "TPD2E2U06DRLR", {
        "1": NC, "2": NC, "3": "USBC_CC1", "4": "GND", "5": "USBC_CC2",
    }, "Package_TO_SOT_SMD:SOT-553", src="TI SLLSEG9C pin functions, DRL package")
    s.flag("VBUS_9V")
    s.flag("GND")

    s.group("USB PD sink. Asks the charger for 9 V and at least 2 A; what offers no 9 V stays at 5 V and U11 stays off")
    s.part("U8", "Interface_USB:HUSB238_xxxDD", "HUSB238_002DD", {
        "VIN": "VBUS_9V", "D+": NC, "D-": NC, "CC1": "USBC_CC1", "CC2": "USBC_CC2", "SDA": NC, "SCL": NC,
        "VSET": "PD_VSET", "ISET": "PD_ISET", "GATE": NC, "GND": "GND",
    }, "Package_DFN_QFN:WDFN-10-1EP_3x3mm_P0.5mm_EP1.8x2.5mm", src="husb238.pdf p.4 pins, p.13 package, p.15 order code")
    s.C("1uF", "VBUS_9V", ref="C117", src="husb238.pdf p.4: 1 uF close to VIN; 25 V part")
    s.R("6.04k 1%", "PD_VSET", "GND", ref="R120", src="husb238.pdf p.9 Table 6: 9 V")
    s.R("10.5k 1%", "PD_ISET", "GND", ref="R121", src="husb238.pdf p.10 Table 7: 2 A")

    s.group("Input switch: opens about 1 s after the charger has gone to 9 V, cuts above 11 V at once and at 2.8 A. Only C117 and C131 hang on the socket before that")
    s.part("U11", "maratus:TPS259474ARPW", "TPS259474ARPWR", {
        "IN": "VBUS_9V", "OUT": "9V_SW", "GND": "GND", "EN/UVLO": "IN_UV", "OVLO": "IN_OV", "ITIMER": "IN_TIMER", "DVDT": "IN_RAMP", "ILM": "IN_ILM",
        "PG": NC, "PGTH": "GND",
    }, "maratus:TI_RPW0010A", src="tps25947.pdf p.5 pins, p.4 variant: circuit breaker, tries again by itself 110 ms after a fault (p.9 tRST): the plug is locked under the cover")
    s.C("1uF 25V", "VBUS_9V", ref="C131", fp=C0603, src="tps25947.pdf p.61: 1 uF at IN; 50 V part. With C117 2 uF on VBUS, USB Type-C allows 10")
    s.R("499k 1%", "VBUS_9V", "IN_UV", ref="R130", src="tps25947.pdf p.8 footnote 2: at least 350 k above 5 V")
    s.R("97.6k 1%", "IN_UV", "GND", ref="R134", src="p.26 equation 1: on at 7.3 V, off at 6.7 V, never on at 5.5 V")
    s.C("10uF 6.3V", "IN_UV", fp=C0603, ref="C134", src="holds U11 off until the charger has to be ready, 285 ms after it began to raise VBUS (USB PD tSrcReady); 10 V part, 4.7 V at most")
    s.R("499k 1%", "VBUS_9V", "IN_OV", ref="R131", src="a divider of its own, so that C134 does not slow the cut")
    s.R("60.4k 1%", "IN_OV", "GND", ref="R132", src="p.27 equation 2: off above 11.1 V, on again below 10.1 V")
    s.R("1.2k 1%", "IN_ILM", "GND", ref="R133", src="p.45 equation 17: 2.78 A; the Dock needs 2.05 A at most")
    s.C("2.2nF 50V", "IN_RAMP", ref="C132", src="p.44 equation 13: 0.9 V/ms, 41 mA into the converters' capacitors; rating VIN + 5 V (p.8)")
    s.C("2.2nF 50V", "IN_TIMER", ref="C133", src="p.45 equation 18: 1.8 ms above the limit are allowed")

    # Two equal converters: what the LEDs draw never comes out of the Core's share.
    for note, out, tag, u, l, hf, cin, bst, ss, cout, en, fb in (
            ("Converter for the Core: screen, sound, radio", "5V_DOCK", "CORE", "U9", "L1", "C118", "C119", "C130", "C121", ("C122", "C123"),
             ("R122", "R123"), ("R124", "R125")),
            ("Converter for the LEDs", "5V_LED", "LED", "U10", "L2", "C124", "C125", "C126", "C127", ("C128", "C129"),
             ("R126", "R127"), ("R128", "R129"))):
        s.group(note + ". 5.1 V, 3 A. Its enable needs about 6.8 V, so a 5 V source never starts it")
        s.part(u, "Regulator_Switching:TPS62933", "TPS62933DRLR", {
            "RT": NC, "EN": f"{tag}_EN", "VIN": "9V_SW", "GND": "GND", "SW": f"{tag}_SW", "BST": f"{tag}_BST", "SS": f"{tag}_SS",
            "FB": f"{tag}_FB"}, "Package_TO_SOT_SMD:SOT-583-8", src="tps62933.pdf p.3 pins; RT open: 500 kHz; 30 V, 3 A (p.5)")
        s.part(l, "Device:L", "4.7uH XAL5030-472MEC", {"1": f"{tag}_SW", "2": out}, "Inductor_SMD:L_Coilcraft_XAL5030-XXX",
               src="4.7 uH, 6.7 A saturation, above the 5.8 A limit of the converter (tps62933.pdf p.6); TI's typical value is 6.8 uH (p.32)")
        s.C("100nF 50V", "9V_SW", ref=hf, src="tps62933.pdf p.32: 0.1 uF at VIN and GND")
        s.C("22uF 25V", "9V_SW", fp=C0805, ref=cin, src="tps62933.pdf p.32: 10 uF; this one keeps about 6 uF at 9 V")
        s.C("100nF", f"{tag}_BST", f"{tag}_SW", ref=bst, src="tps62933.pdf p.29: 0.1 uF, 16 V")
        s.C("33nF", f"{tag}_SS", ref=ss, src="tps62933.pdf p.29: about 5 ms soft start")
        for ref in cout:
            s.C("22uF 25V", out, fp=C0805, ref=ref, src="tps62933.pdf p.32 Table 10-2: 20 uF effective, two keep 21 uF at 5 V")
        s.R("100k 1%", "9V_SW", f"{tag}_EN", ref=en[0], src="tps62933.pdf p.6: on at 1.21 V, off at 1.17 V")
        s.R("21.5k 1%", f"{tag}_EN", "GND", ref=en[1], src="on at 6.8 V, off at 6.4 V nominal, never on at 5.5 V")
        s.R("53.6k 1%", out, f"{tag}_FB", ref=fb[0], src="tps62933.pdf p.29 equation 14: 0.8 V x (1 + 53.6 / 10) = 5.09 V")
        s.R("10k 1%", f"{tag}_FB", "GND", ref=fb[1])

    s.group("RJ45 with 10/100 magnetics - pairs from the Core's PHY, centre taps to capacitors")
    s.part("J2", "Connector:RJ45_Wuerth_7499010121A", "7499010121A", {
        "1": "ETH_TX_P", "2": "ETH_TCT", "3": "ETH_TX_N", "4": "ETH_RX_P", "5": "ETH_RCT", "6": "ETH_RX_N", "7": NC,
        "8": "CHASSIS", "9": NC, "10": NC, "11": NC, "12": NC, "SH": "CHASSIS",
    }, "maratus:RJ45_Wuerth_7499010121A_Edge",
        src="wurth_7499010121A.pdf p.1 schematic. Transmit pair of the Core's PHY on TD, receive pair on RD")
    s.C("100nF", "ETH_TCT", ref="C103", src="IP101G datasheet p.7, p.55: centre tap to a capacitor, no supply")
    s.C("100nF", "ETH_RCT", ref="C104")
    s.R("1M 1% HV", "CHASSIS", "GND", fp="Resistor_SMD:R_1206_3216Metric", ref="R103",
        src="Yageo RV1206 500 V max. Shield bleed only. No isolation rating implied.")
    s.C("1nF 2kV", "CHASSIS", fp="Capacitor_SMD:C_1206_3216Metric", ref="C105", src="assumption, same reason")
    s.flag("CHASSIS")

    s.group("Cable to the contact board - ready-made 10-way JST PH, straight through. Wire 1 feeds the LEDs, 3 and 4 the Core")
    s.part("J3", "Connector_Generic:Conn_01x10", "B10B-PH-K-S", {
        "1": "5V_LED", "2": "GND", "3": "5V_DOCK", "4": "5V_DOCK", "5": "GND", "6": "ETH_TX_P", "7": "ETH_TX_N", "8": "GND", "9": "ETH_RX_P", "10": "ETH_RX_N",
    }, "Connector_JST:JST_PH_B10B-PH-K_1x10_P2.00mm_Vertical", src="jst_ePH.pdf p.1; same pin order as the contact board")

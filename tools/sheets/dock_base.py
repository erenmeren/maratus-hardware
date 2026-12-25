"""dock-base: the Dock's base board. USB-C power input, RJ45 jack with magnetics, harness to the contact board.

Sources (docs/reference/): GCT_USB4105_drawing.pdf, smaj5.0a_vishay.pdf, wurth_7499010121A.pdf p.1 (pins: 1 TD+,
2 CTD, 3 TD-, 4 RD+, 5 CRD, 6 RD-, 8 chassis side of the 1 nF / 2 kV capacitor, 9-12 LEDs; 1:1 turns ratio),
jst_ePH.pdf, IP101G_preliminary_datasheet_lcsc.pdf p.7 and p.55 (centre taps go to capacitors, not to a supply).
The PHY sits in the Core; this board only carries the magnetics. No LED signals come over the rear socket, so the
jack's LEDs stay dark.
"""
from sch import NC, C0805

SMA = "Diode_SMD:D_SMA"


def build(s):
    s.group("USB-C power input - 5 V only, no data")
    s.part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB4105-GF-A", {
        "VBUS": "VIN", "GND": "GND", "SHIELD": "GND", "CC1": "USBC_CC1", "CC2": "USBC_CC2",
        "D+": NC, "D-": NC, "SBU1": NC, "SBU2": NC,
    }, "maratus:USB4105_GF_A_R024",
        src="GCT_USB4105_drawing.pdf p.1. The Core's own mux and TVS follow on its VIN pads")
    s.retire("R101", "R102")  # Rd is inside TUSB320LAI.
    s.part("D1", "Diode:SMAJ5.0CA", "SMAJ5.0CA", {"1": "VIN", "2": "GND"}, SMA,
           src="smaj5.0a_vishay.pdf p.2: stand-off 5.0 V, clamp 9.2 V at 43.5 A")
    s.C("4.7uF 16V", "VIN", fp=C0805, src="Type-C input before the controlled output stages")
    s.C("100nF", "VIN")
    s.flag("VIN")
    s.flag("GND")

    s.group("RJ45 with 10/100 magnetics - pairs from the Core's PHY, centre taps to capacitors")
    s.part("J2", "Connector:RJ45_Wuerth_7499010121A", "7499010121A", {
        "1": "ETH_TX_P", "2": "ETH_TCT", "3": "ETH_TX_N", "4": "ETH_RX_P", "5": "ETH_RCT", "6": "ETH_RX_N", "7": NC,
        "8": "CHASSIS", "9": NC, "10": NC, "11": NC, "12": NC, "SH": "CHASSIS",
    }, "maratus:RJ45_Wuerth_7499010121A_Edge",
        src="wurth_7499010121A.pdf p.1 schematic. Transmit pair of the Core's PHY on TD, receive pair on RD")
    s.C("100nF", "ETH_TCT", src="IP101G datasheet p.7, p.55: centre tap to a capacitor, no supply")
    s.C("100nF", "ETH_RCT")
    s.R("1M 1% HV", "CHASSIS", "GND", fp="Resistor_SMD:R_1206_3216Metric",
        src="Yageo RV1206 500 V max. Shield bleed only. No isolation rating implied.")
    s.C("1nF 2kV", "CHASSIS", fp="Capacitor_SMD:C_1206_3216Metric", src="assumption, same reason")
    s.flag("CHASSIS")

    s.group("Cable to the contact board - ready-made 8-way JST PH, straight through")
    s.part("J3", "Connector_Generic:Conn_01x08", "B8B-PH-K-S", {
        "1": "PATH_A", "2": "PATH_B", "3": "GND", "4": "ETH_TX_P", "5": "ETH_TX_N", "6": "GND", "7": "ETH_RX_P", "8": "ETH_RX_N",
    }, "Connector_JST:JST_PH_B8B-PH-K_1x08_P2.00mm_Vertical", src="jst_ePH.pdf p.1; same pin order as the contact board")

    s.group("Hot plug. Input clamp and controlled turn-on for U2, U3 and U5.")
    s.part("U6", "maratus:TPS259531", "TPS259531DSGR", {
        "1": NC, "2": "FUSE_EN", "3": "VIN", "4": "VIN", "5": "VSAFE", "6": NC,
        "7": "FUSE_ILM", "8": "GND", "9": "GND",
    }, "maratus:TI_DSG0008A", src="TI SLVSE57C sections 6, 7, 8.3, 11. dVdt open, FLT unused")
    s.R("10k", "VIN", "FUSE_EN", ref="R113", src="EN divider keeps pin below 6 V at 9.2 V TVS clamp")
    s.R("10k", "FUSE_EN", "GND", ref="R114")
    s.R("1.54k 1%", "FUSE_ILM", "GND", ref="R115", src="TI TPS2595 equation 4. Limit before a 3 A source is recognised; the branches are off then.")
    s.C("100nF", "VIN", ref="C114")
    s.C("100nF", "VSAFE", ref="C115")
    s.group("3.3 V for CC detection. No MCU needed. Keep VDD below the TUSB320LAI 5 V operating ceiling.")
    s.part("U5", "maratus:TPS70933DBV", "TPS70933DBVR", {
        "1": "VSAFE", "2": "GND", "3": NC, "4": NC, "5": "CC_3V3",
    }, "Package_TO_SOT_SMD:SOT-23-5", src="TPS709 SBVS186H DBV Table 5-1. EN open per section 7.4. C107 per section 8.1.1")
    s.C("1uF 25V", "VSAFE", fp="Capacitor_SMD:C_0603_1608Metric", ref="C106")
    s.C("4.7uF 10V", "CC_3V3", fp="Capacitor_SMD:C_0603_1608Metric", ref="C107")
    s.C("100nF", "CC_3V3", ref="C108")
    s.group("Type-C UFP. OUT1 low for either 1.5 or 3 A, high impedance for default current or detach.")
    s.part("U1", "maratus:TUSB320LAI", "TUSB320LAIRWBR", {
        "1": "USBC_CC1", "2": "USBC_CC2", "3": "GND", "4": "VBUS_DET", "5": NC, "6": NC,
        "7": "CC_OUT1", "8": "CC_OUT2", "9": NC, "10": "GND", "11": "GND", "12": "CC_3V3",
    }, "maratus:TI_RWB0012A", src="TI SLLSEQ8D Tables 1 and 3. PORT and EN_N low. ADDR floating.")
    s.R("499k 1%", "VIN", "DET_A", ref="R104", src="899k total, 890.01..907.99k at 1%, TI range 855..920k")
    s.R("200k 1%", "DET_A", "DET_B", ref="R109")
    s.R("200k 1%", "DET_B", "VBUS_DET", ref="R110")
    # BC1.2 detection (U4, D4) and the gate on 1.5 A sources (Q1, Q2, D3) went with Rev E5: only a 3 A source is accepted.
    s.retire("U4", "D4", "C113", "Q1", "Q2", "D3", "R105", "R106", "R111", "R112")
    s.group("Two current-limited branches, one for each 5 V pin of the Core's socket. On only with a 3 A source (CC_3A).")
    for ref, side in (("U2", "A"), ("U3", "B")):
        s.part(ref, "maratus:TPS2553DBV", "TPS2553DBVR", {
            "1": "VSAFE", "2": "GND", "3": "CC_3A", "4": NC, "5": "LIMIT_" + side, "6": "PATH_" + side,
        }, "Package_TO_SOT_SMD:SOT-23-6", src="TI TPS2553 DBV active high, equations 1-3, no QOD")
        s.R("19.1k 1%", "LIMIT_" + side, "GND", ref="R107" if side == "A" else "R108")
        s.C("100nF", "VSAFE", ref="C109" if side == "A" else "C111")
        s.C("100nF", "PATH_" + side, ref="C110" if side == "A" else "C112")

    s.group("J1 configuration channel protection")
    s.part("D2", "Power_Protection:TPD2E2U06DRL", "TPD2E2U06DRLR", {
        "1": NC, "2": NC, "3": "USBC_CC1", "4": "GND", "5": "USBC_CC2",
    }, "Package_TO_SOT_SMD:SOT-553", src="TI SLLSEG9C pin functions, DRL package")

    s.group("Three ampere advertisement only: CC_3A opens both branches and raises the eFuse's limit")
    s.R("10k", "CC_3V3", "CC_OUT1", ref="R116")
    s.R("10k", "CC_3V3", "CC_OUT2", ref="R117")
    s.part("U7", "maratus:SN74LVC1G02DBV", "SN74LVC1G02DBVR", {
        "A": "CC_OUT1", "B": "CC_OUT2", "GND": "GND", "VCC": "CC_3V3", "Y": "CC_3A",
    }, "Package_TO_SOT_SMD:SOT-23-5", src="TI TUSB320LAI Table 3, OUT1 and OUT2 both low. TI SN74LVC1G02 DBV.")
    s.C("100nF", "CC_3V3", ref="C116")
    s.part("Q3", "Transistor_FET:AO3400A", "AO3400A", {"G": "CC_3A", "S": "GND", "D": "ILM_BOOST"},
           "Package_TO_SOT_SMD:SOT-23", src="Switch a parallel setting resistor only when U7 detects 3 A")
    s.R("100k", "CC_3A", "GND", ref="R118")
    s.R("1.5k 1%", "FUSE_ILM", "ILM_BOOST", ref="R119", src="TI TPS2595 equation 4 with R115 beside it: 2.67 A nominal, below the source's 3 A")

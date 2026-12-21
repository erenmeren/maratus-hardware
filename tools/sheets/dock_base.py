"""dock-base: the Dock's base board. USB-C power input, RJ45 jack with magnetics, harness to the contact board.

Sources (docs/reference/): GCT_USB4105_drawing.pdf, smaj5.0a_vishay.pdf, wurth_7499010121A.pdf p.1 (pins: 1 TD+,
2 CTD, 3 TD-, 4 RD+, 5 CRD, 6 RD-, 8 chassis side of the 1 nF / 2 kV capacitor, 9-12 LEDs; 1:1 turns ratio),
jst_ePH.pdf, IP101G_preliminary_datasheet_lcsc.pdf p.7 and p.55 (centre taps go to capacitors, not to a supply).
The PHY sits in the Core; this board only carries the magnetics. No LED signals come over the rear pads, so the
jack's LEDs stay dark.
"""
from sch import NC, C0805

SMA = "Diode_SMD:D_SMA"


def build(s):
    s.group("USB-C power input - 5 V only, no data")
    s.part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB4105-GF-A", {
        "VBUS": "VIN", "GND": "GND", "SHIELD": "GND", "CC1": "USBC_CC1", "CC2": "USBC_CC2",
        "D+": NC, "D-": NC, "SBU1": NC, "SBU2": NC,
    }, "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
        src="GCT_USB4105_drawing.pdf p.1. The Core's own mux and TVS follow on its VIN pads")
    s.retire("R101", "R102")  # Rd is inside STUSB4500L.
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
    s.R("1M", "CHASSIS", "GND", src="assumption: shield and jack chassis bleed to GND; review for EMC")
    s.C("1nF 2kV", "CHASSIS", fp="Capacitor_SMD:C_1206_3216Metric", src="assumption, same reason")
    s.flag("CHASSIS")

    s.group("Harness to the contact board - JST PH, 8 wires")
    s.part("J3", "Connector_Generic:Conn_01x08", "B8B-PH-K-S", {
        "1": "PATH_A", "2": "PATH_B", "3": "GND", "4": "ETH_TX_P", "5": "ETH_TX_N", "6": "GND", "7": "ETH_RX_P", "8": "ETH_RX_N",
    }, "Connector_JST:JST_PH_B8B-PH-K_1x08_P2.00mm_Vertical", src="jst_ePH.pdf p.1; same pin order as the contact board")

    s.group("USB-C sink with dead battery Rd. Require a 5 V / 3 A advertisement before enabling the contacts.")
    s.part("U1", "maratus:STUSB4500L", "STUSB4500LQTR", {
        "1": "USBC_CC1", "2": "USBC_CC1", "3": "GND", "4": "USBC_CC2", "5": "USBC_CC2", "6": "GND",
        "7": NC, "8": NC, "9": NC, "10": "GND", "11": NC, "12": "GND", "13": "GND", "14": NC, "15": NC,
        "16": "SNK_EN_N", "17": NC, "18": "VS_DISCH", "19": NC, "20": "RP_3A_N", "21": "VREG_1V2",
        "22": "GND", "23": "VREG_2V7", "24": "VIN", "25": "GND",
    }, "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.75x2.75mm",
       src="ST DS13102 Rev 6, QFN Table 1, Table 4, Figure 9. 5 V-only L variant.")
    s.C("1uF", "VREG_1V2")
    s.C("1uF", "VREG_2V7")
    s.C("1uF", "VIN")
    s.R("1k", "VIN", "VS_DISCH", src="DS13102 Fig 9 receptacle side discharge")
    s.part("Q1", "Transistor_FET:AO3401A", "AO3401A", {"G": "SNK_EN_N", "S": "VIN", "D": "GATED_5V"},
           "Package_TO_SOT_SMD:SOT-23", src="AOS AO3401A 1=gate 2=source 3=drain, ST DS13102 sec. 2.2.10")
    s.R("100k", "VIN", "SNK_EN_N")
    s.R("10k", "VIN", "RP_3A_N")
    s.flag("GATED_5V")
    s.group("Separate protected outputs. Keep pins 1 and 2 separate up to the Core targets.")
    for ref, side in (("U2", "A"), ("U3", "B")):
        s.part(ref, "maratus:TPS2552DBV", "TPS2552DBVR", {
            "1": "GATED_5V", "2": "GND", "3": "RP_3A_N", "4": NC, "5": "LIMIT_" + side, "6": "PATH_" + side,
        }, "Package_TO_SOT_SMD:SOT-23-6", src="TI TPS2552 DBV active low, 20k current limit, no QOD")
        s.R("20k 1%", "LIMIT_" + side, "GND")
        s.C("100nF", "GATED_5V")
        s.C("100nF", "PATH_" + side)

    s.group("J1 configuration channel protection")
    s.part("D2", "Power_Protection:TPD2E2U06DRL", "TPD2E2U06DRLR", {
        "1": NC, "2": NC, "3": "USBC_CC1", "4": "GND", "5": "USBC_CC2",
    }, "Package_TO_SOT_SMD:SOT-553", src="TI SLLSEG9C pin functions, DRL package")

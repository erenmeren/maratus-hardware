"""Dock contact board, 42 x 11 mm and a tab: the 2 x 12 pin header for the Core's rear socket, the cable to the
base board and the light line's driver.

Sources (docs/reference/): xfcn_pz254v-12-24p.pdf, jst_ePH.pdf p.1, jst_sr_sz.pdf, sn74lvc1t45.pdf.
"""
from sch import NC, C0805

# The Core's P1 (expansion.py). The light line takes its 5 V (V_ACC, the Core's switch U9), its data (GPIO22) and the level
# shifter's 3V3 from the Core; USB and the other free GPIO end here.
ROWS = {
    "a": ("GND", "ETH_TX_P", "ETH_TX_N", "GND", "3V3", "ETH_RX_P", "ETH_RX_N", "GND", NC, NC, "DOCK_ID", "GND"),
    "b": ("PATH_A", "PATH_B", NC, NC, NC, NC, NC, NC, NC, NC, "LIGHT_DATA", "V_ACC"),
}
CABLE = ("PATH_A", "PATH_B", "GND", "ETH_TX_P", "ETH_TX_N", "GND", "ETH_RX_P", "ETH_RX_N")


def build(s):
    s.group("Cable to the base board, on the back. Same pin order as J3 there")
    s.part("J1", "Connector_Generic:Conn_01x08", "B8B-PH-K-S", {str(i): n for i, n in enumerate(CABLE, 1)},
           "Connector_JST:JST_PH_B8B-PH-K_1x08_P2.00mm_Vertical", src="jst_ePH.pdf p.1: 2 A per contact with AWG 24")
    s.flag("GND")
    s.group("Pin header into the Core's rear socket P1, contact for contact")
    s.part("P1", "Connector_Generic:Conn_02x12_Row_Letter_First", "PZ254V-12-24P",
           {f"{row}{i}": net for row, nets in ROWS.items() for i, net in enumerate(nets, 1)},
           "maratus:PinHeader_XFCN_PZ254V-12-24P", src="xfcn_pz254v-12-24p.pdf: 3 A per contact, pins 6.0 mm, tails 3.0 mm")
    s.group("Dock identification at a11. The Core supplies a 10 k pull-up to 3V3.")
    s.R("1k", "DOCK_ID", "GND", src="R601 and this 1% resistor establish a nominal 0.30 V at the ID node")

    s.group("Light line J2 - 5 V addressable LEDs in the Dock's upper edge, supply from the Core's V_ACC (its U9), data raised to 5 V")
    # Pins 1 GND, 2 data, 3 5 V. The Core's U9 limits the supply to 0.638 A at most, the contacts carry 0.7 A.
    s.part("J2", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "SM03B-SRSS-TB", {
        "1": "GND", "2": "LIGHT_DOUT", "3": "V_ACC", "MP": "GND",
    }, "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
           src="jst_sr_sz.pdf p.1: 0.7 A, 50 V, land pattern, 2.95 mm high, 4.85 mm deep with the plug; p.3: SM03B-SRSS-TB")
    s.part("U1", "Logic_LevelTranslator:SN74LVC1T45DRL", "SN74LVC1T45DRLR", {
        "VCCA": "3V3", "GND": "GND", "A": "LIGHT_DATA", "B": "LIGHT_5V", "DIR": "3V3", "VCCB": "V_ACC",
    }, "Package_TO_SOT_SMD:SOT-563",
           src="sn74lvc1t45.pdf p.2 Table 4-1 (DRL), p.14 Table 7-1: DIR high = A to B. p.1: with V_ACC off both ports are "
               "high impedance, so the P4 does not feed the LEDs")
    s.R("470R", "LIGHT_5V", "LIGHT_DOUT", ref="R102", src="series, 11 mA at 5 V into a short at J2")
    s.R("100k", "LIGHT_DATA", "GND", ref="R103", src="data low while the Core's GPIO22 is an input")
    s.C("100nF", "3V3", ref="C101", src="sn74lvc1t45.pdf p.17 section 8.4.1: bypass capacitors on both supplies")
    s.C("100nF", "V_ACC", ref="C102", src="as C101")
    s.C("10uF 10V", "V_ACC", fp=C0805, ref="C103", src="at the LEDs' supply pin")
    s.flag("3V3")
    s.flag("V_ACC")

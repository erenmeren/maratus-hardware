"""expansion: rear socket P1 (2 x 12 at 2.54 mm) and its protection parts.

Sources: docs/design-spec.md section 7 (pad table, ACC_ID network, series and pull-up values).
Datasheets (docs/reference/, PDF page indexes): tpd4e05u06.pdf, tpd4e02b04.pdf, bat54s_onsemi.pdf.
P1 footprint: tools/maratus_lib.py socket(), from kinghelm_kh-2.54fh-2x12p-h5.0.pdf.
Since 2026-12-14 (replan round, out/replan/maps/eth-esd.md section 8 and conclusion): the Ethernet pairs have their first
ESD stage here, at the contacts (D604, D605), and the ESD arrays are drawn flow-through on TI's DQA land pattern.
"""
from sch import NC

ESD = "Power_Protection:TPD4E05U06DQA"
ESD_ETH = "Power_Protection:TPD4E02B04DQA"
ESD_FP = "maratus:Texas_DQA0010A_USON-10_2.5x1.0mm_P0.5mm"


def build(s):
    s.retire("R609")    # 1M on ACC_USB_DP, not fitted, taken off on 2026-12-14 (chip revision v3.x, HDG p.21)
    s.group("P1 rear socket - 2 x 12 at 2.54 mm on the board's back, closed by a plug when nothing is in it")
    # Put in turned by half a turn, a plug that carries 5 V on b1 and b2 meets GND (a12) and ACC_ID (a11, 10k in series).
    s.part("P1", "Connector_Generic:Conn_02x12_Row_Letter_First", "KH-2.54FH-2X12P-H5.0", {
        "a1": "GND", "a2": "ETH_TX_P", "a3": "ETH_TX_N", "a4": "GND", "a5": "3V3", "a6": "ETH_RX_P", "a7": "ETH_RX_N",
        "a8": "GND", "a9": "ACC_USB_DP", "a10": "ACC_USB_DN", "a11": "ACC_ID", "a12": "GND",
        "b1": "VIN", "b2": "VIN", "b3": "GPIO26_PAD", "b4": "GPIO27_PAD", "b5": "GPIO32_PAD", "b6": "ACC_IO1_PAD",
        "b7": "ACC_IO2_PAD", "b8": "ACC_INT_N_PAD", "b9": "GPIO20_PAD", "b10": "GPIO21_PAD", "b11": "GPIO22_PAD",
        "b12": "V_ACC",
    }, "maratus:PinSocket_Kinghelm_KH-2.54FH-2X12P-H5.0",
        src="kinghelm_kh-2.54fh-2x12p-h5.0.pdf: 3 A per contact, 20 mOhm max, body 30.98 x 5.0 x 5.0 mm, holes 1.02 mm")

    s.group("Accessory ID - 10k pull-up, 10k series, clamp to the rails; the 0.1 uF sits at the ADC pin on p4-core")
    s.R("10k 1%", "3V3", "ACC_ID", src="design-spec 7")
    s.R("10k 1%", "ACC_ID", "ACC_ID_ADC", src="design-spec 7")
    s.part("D601", "Diode:BAT54S", "BAT54S", {"A": "GND", "K": "3V3", "COM": "ACC_ID_ADC"},
           "Package_TO_SOT_SMD:SOT-23", src="bat54s_onsemi.pdf p.1: pin 1 anode, 2 cathode, 3 common; 30 V, 200 mA")

    s.group("Accessory IO - 100R series, 10k pull-ups, ESD array on the pad side")
    for net in ("ACC_IO1", "ACC_IO2", "ACC_INT_N"):
        s.R("100R", net, net + "_PAD", src="design-spec 7")
        s.R("10k", "3V3", net, src="design-spec 7")
    s.part("D602", ESD, "TPD4E05U06DQA", {
        "D1+": "ACC_IO1_PAD", "D1-": "ACC_IO2_PAD", "D2+": "ACC_INT_N_PAD", "D2-": "ACC_ID", "GND": "GND", "NC": NC,
    }, ESD_FP, src="tpd4e05u06.pdf p.4 Table 4-2: 1 D1+, 2 D1-, 3 GND, 4 D2+, 5 D2-, 8 GND, others NC. p.7: stand-off "
                    "5.5 V; land pattern p.29")

    s.group("Accessory USB (P4 high-speed PHY, host) - ESD array at the contacts, flow-through: pins 9 and 10 "
            "(NC inside) carry each line on")
    # DN on pin 1 and out of pin 10, DP on pin 2 and out of pin 9: pin 1 is on the side of a9 (ACC_USB_DN). A
    # TPD4E05U06, not a TPD4E02B04: DP/DM swing 0 to 5 V and V_ACC (b9, up to about 6 V) is next to a9; the TPD4E05U06
    # does not conduct below its 6.5 V minimum breakdown (eth-esd.md section 7 item 4, CORRECTION).
    s.part("D603", ESD, "TPD4E05U06DQA", {
        "1": "ACC_USB_DN", "10": "ACC_USB_DN", "2": "ACC_USB_DP", "9": "ACC_USB_DP", "3": "GND", "8": "GND",
        "4": NC, "5": NC, "6": NC, "7": NC,
    }, ESD_FP, src="tpd4e05u06.pdf p.4 Table 4-2 (6, 7, 9, 10 NC for straight-through routing), p.7 VBR 6.5 V min, "
                   "p.1 0.42-0.5 pF typical per line (design-spec 7 asks for at most 1 pF); land pattern p.29. No 1M "
                   "pull-down on DP: chip revision v3.x does not need it (HDG p.21)")

    s.group("Ethernet pairs - first ESD stage at the contacts, one TPD4E02B04 per pair, flow-through: pins 9 and 10 (NC "
            "inside) carry each line on (the second stage is D501 at the PHY)")
    # pin 1 on the N line and pin 2 on the P line, each carried on out of the opposite pin 10 or 9; pins 4 to 7 open
    for ref, p, n in (("D604", "ETH_TX_P", "ETH_TX_N"), ("D605", "ETH_RX_P", "ETH_RX_N")):
        s.part(ref, ESD_ETH, "TPD4E02B04DQA", {
            "1": n, "10": n, "2": p, "9": p, "3": "GND", "8": "GND", "4": NC, "5": NC, "6": NC, "7": NC,
        }, ESD_FP, src="tpd4e02b04.pdf p.3 pins (1, 2, 4, 5 IO; 3, 8 GND; 6, 7, 9, 10 NC for straight-through "
                       "routing), p.4 IO -3.6 to 3.6 V, p.5 VBRF 5.5 V min, 0.25 pF typ, 8.8 V at 5 A TLP, p.15 as close "
                       "to the connector as possible; land pattern p.24. eth-esd.md section 7")

    s.group("Free GPIO at the socket - 100R series and an ESD array on the socket's side, as the accessory IO")
    for k, net in enumerate(("GPIO26", "GPIO27", "GPIO32", "GPIO20", "GPIO21", "GPIO22")):
        s.R("100R", net, net + "_PAD", ref=f"R{610 + k}", src="as ACC_IO1")
    for ref, a, b, c in (("D606", "GPIO26", "GPIO27", "GPIO32"), ("D607", "GPIO20", "GPIO21", "GPIO22")):
        s.part(ref, ESD, "TPD4E05U06DQA", {
            "D1+": a + "_PAD", "D1-": b + "_PAD", "D2+": c + "_PAD", "D2-": NC, "GND": "GND", "NC": NC,
        }, ESD_FP, src="tpd4e05u06.pdf p.4 Table 4-2, as D602; the fourth line is not used")

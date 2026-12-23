"""misc: buzzer, user key (the service switch until 2026-12-12), USB-C data, light line. (The unfitted camera connector J3 was taken off on 2026-11-30.)

Sources: docs/design-spec.md sections 4 and 9; SCH_ESP32-P4X_FUNCTION_EV_BOARD_V1.7_20260203.pdf p.3
(CSI connector J9 pin order). Datasheets in docs/reference/ (PDF page indexes): usblc6-2.pdf,
cmt-8504-100-smt.pdf, ao3400a.pdf, mbr0540.pdf, ck_kmr2.pdf, pesd5v0s1ba.pdf, jst_sr_sz.pdf, sn74lvc1t45.pdf.
"""
from sch import NC, C0805


def build(s):
    s.group("USB-C data - ESD at the connector side, 22R series to the P4 USB-Serial-JTAG pins")
    s.part("D701", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", {
        "I/O1": "USBC_CONN_DP", "I/O2": "USBC_CONN_DN", "VBUS": "VBUS", "GND": "GND",
    }, "Package_TO_SOT_SMD:SOT-23-6", src="usblc6-2.pdf p.1: 1 and 6 I/O1, 2 GND, 3 and 4 I/O2, 5 VBUS. p.2: 3.5 pF max")
    s.R("22R", "USB_LINK_DP", "USBC_DP", src="design-spec 4: series 22R on GPIO25 (D+)")
    s.R("22R", "USB_LINK_DN", "USBC_DN", src="design-spec 4: series 22R on GPIO24 (D-)")

    s.group("Buzzer - 5 V magnetic transducer on 5V_SYS, low-side N-MOSFET, flyback diode, gate pull-down")
    s.part("BZ701", "Device:Buzzer", "CMT-8504-100-SMT", {"+": "BUZZER_P", "-": "BUZZER_N"},
           "Buzzer_Beeper:MagneticBuzzer_CUI_CMT-8504-100-SMT",
           src="cmt-8504-100-smt.pdf p.1: rated 5 V, 1-6 V, 150 mA max, 4 kHz, 100 dB at 10 cm, coil 12-18 ohm. "
               "p.2: + pad top left, - pad bottom left, two dummy pads (footprint pads 1, 2, 3 and 4)")
    s.R("0R", "5V_SYS", "BUZZER_P", src="buzzer is rated 5 V; keeps its 4 kHz current pulses off 3V3")
    s.C("10uF 10V", "BUZZER_P", fp=C0805, src="assumption: local reservoir for the coil current pulses")
    s.part("D702", "Diode:MBR0540", "MBR0540", {"K": "BUZZER_P", "A": "BUZZER_N"}, "Diode_SMD:D_SOD-123",
           src="flyback across the coil, design-spec 9. Same part as D401. mbr0540.pdf p.2: 40 V, 0.5 A average, "
               "1.0 A repetitive peak; coil peak is 5.5 V / 12 ohm = 0.46 A")
    s.part("Q701", "Transistor_FET:AO3400A", "AO3400A", {"G": "BUZZER_GATE", "S": "GND", "D": "BUZZER_N"},
           "Package_TO_SOT_SMD:SOT-23", src="ao3400a.pdf p.1-2: 30 V, 5.7 A, under 48 mOhm at 2.5 V gate drive, "
                                            "threshold 0.65-1.45 V. Replaces 2N7002 (too weak for 0.46 A)")
    s.R("100R", "BUZZER_PWM", "BUZZER_GATE", src="assumption: gate series resistor")
    s.R("100k", "BUZZER_GATE", "GND", src="design-spec 9: 100k pull-down")

    s.group("User key - on the board's back under a flush key in the rear face, active low")
    s.part("SW701", "Switch:SW_Push_Shielded", "KMR231G LFS", {"1": "SERVICE_BTN_N", "2": "GND", "SH": "GND"},
           "Button_Switch_SMD:SW_Push_1P1T-SH_NO_CK_KMR2xxG",
           src="ck_kmr2.pdf p.1: 3.0 N, 0.25 mm travel, 150,000 cycles, 1.9 mm high; p.2: G version, pad 5 (SH here) "
               "ties the frame to GND, recommended layout 5.0 x 2.6 mm as KiCad's footprint (owner, 2026-12-12: a "
               "flush key on the back at E; design-spec 9). Until then the side-actuated B3U-3000P at the bottom edge")
    s.R("10k", "3V3", "SERVICE_BTN_N", src="design-spec 9")
    s.C("100nF", "SERVICE_BTN_N", src="assumption: debounce")
    s.part("D703", "Device:D_TVS", "PESD5V0S1BA", {"1": "SERVICE_BTN_N", "2": "GND"}, "Diode_SMD:D_SOD-323",
           src="pesd5v0s1ba.pdf p.2 (pins K1, K2, bidirectional), p.3 (30 kV contact, IEC 61000-4-2), p.4 (5 V "
               "standoff, 35 pF), p.8 (SOD323 footprint). Beside SW701 (owner, 2026-12-01; design-spec 11 item 13)")

    s.group("USB service port - hardware disconnect when J1 VBUS is absent")
    s.part("U14", "maratus:TS3USB31ERSE", "TS3USB31ERSER", {
        "1": "USB_ISOLATE", "2": "USBC_CONN_DP", "3": "USB_LINK_DP", "4": "GND",
        "5": "USB_LINK_DN", "6": "USBC_CONN_DN", "7": NC, "8": "3V3",
    }, "maratus:TI_RSE0008A", src="TI TS3USB31E sections 6, 11 and 12. OE high opens both paths.")
    s.C("100nF", "3V3", ref="C703")
    s.R("10k", "3V3", "USB_ISOLATE", ref="R707")
    s.part("U15", "maratus:TPS3700DDC", "TPS3700DDCR", {
        "1": NC, "2": "GND", "3": "GND", "4": "VBUS_DIV", "5": "3V3", "6": "USB_ISOLATE",
    }, "Package_TO_SOT_SMD:SOT-23-6", src="TI TPS3700 DDC pinout. Comparator B sinks OE when J1 exceeds 3.62 V nominal.")
    s.C("100nF", "3V3", ref="C704")
    s.R("31.6k 0.1%", "VBUS", "VBUS_DIV", ref="R708")
    s.R("3.92k 0.1%", "VBUS_DIV", "GND", ref="R709")

    s.group("Light line J4 - 5 V addressable LEDs in the housing, supply from V_ACC (U9), data raised to 5 V")
    # Pins 1 GND, 2 data, 3 5 V. U9 limits the supply to 0.638 A at most, the contacts carry 0.7 A.
    s.part("J4", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "SM03B-SRSS-TB", {
        "1": "GND", "2": "LIGHT_DOUT", "3": "V_ACC", "MP": "GND",
    }, "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
           src="jst_sr_sz.pdf p.1: 0.7 A, 50 V, land pattern, 2.95 mm high, 4.85 mm deep with the plug; p.3: SM03B-SRSS-TB")
    s.part("U18", "Logic_LevelTranslator:SN74LVC1T45DRL", "SN74LVC1T45DRLR", {
        "VCCA": "3V3", "GND": "GND", "A": "LIGHT_DATA", "B": "LIGHT_5V", "DIR": "3V3", "VCCB": "V_ACC",
    }, "Package_TO_SOT_SMD:SOT-563",
           src="sn74lvc1t45.pdf p.2 Table 4-1 (DRL), p.14 Table 7-1: DIR high = A to B. p.1: with V_ACC off both ports are "
               "high impedance, so the P4 does not feed the LEDs. Same part as U12")
    s.R("470R", "LIGHT_5V", "LIGHT_DOUT", ref="R710", src="series, 11 mA at 5 V into a short at J4")
    s.R("100k", "LIGHT_DATA", "GND", ref="R711", src="data low while GPIO33 is an input")
    s.C("100nF", "3V3", ref="C705", src="sn74lvc1t45.pdf p.17 section 8.4.1: bypass capacitors on both supplies")
    s.C("100nF", "V_ACC", ref="C706", src="as C705")
    s.C("10uF 10V", "V_ACC", fp=C0805, ref="C707", src="at the LEDs' supply pin: C113 stands at the rear contacts, 45 mm away")

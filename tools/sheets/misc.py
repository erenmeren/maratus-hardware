"""misc: speaker, user key (the service switch until 2026-12-12), USB-C data, light line. (The unfitted camera connector J3 was taken off on 2026-11-30.)

Sources: docs/design-spec.md sections 4 and 9; SCH_ESP32-P4X_FUNCTION_EV_BOARD_V1.7_20260203.pdf p.3
(CSI connector J9 pin order). Datasheets in docs/reference/ (PDF page indexes): usblc6-2.pdf,
fuet_fs-1340.pdf, max98357a.pdf, ck_kmr2.pdf, pesd5v0s1ba.pdf, jst_sr_sz.pdf, sn74lvc1t45.pdf.
"""
from sch import NC, C0805


def build(s):
    s.group("USB-C data - ESD at the connector side, 22R series to the P4 USB-Serial-JTAG pins")
    s.part("D701", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", {
        "I/O1": "USBC_CONN_DP", "I/O2": "USBC_CONN_DN", "VBUS": "VBUS", "GND": "GND",
    }, "Package_TO_SOT_SMD:SOT-23-6", src="usblc6-2.pdf p.1: 1 and 6 I/O1, 2 GND, 3 and 4 I/O2, 5 VBUS. p.2: 3.5 pF max")
    s.R("22R", "USB_LINK_DP", "USBC_DP", src="design-spec 4: series 22R on GPIO25 (D+)")
    s.R("22R", "USB_LINK_DN", "USBC_DN", src="design-spec 4: series 22R on GPIO24 (D-)")

    s.group("Speaker - mono class D amplifier with an I2S input on 5V_SYS, 8 ohm 1 W surface-mount speaker")
    s.retire("BZ701", "Q701", "D702", "C701", "R703", "R704", "R705")    # the buzzer and its driver, until Core E3
    s.part("U19", "maratus:MAX98357AETE", "MAX98357AETE+T", {
        "1": "AUDIO_DIN", "2": "5V_SYS", "3": "GND", "4": "AUDIO_SD_N", "5": NC, "6": NC, "7": "5V_SYS", "8": "5V_SYS",
        "9": "SPK_P", "10": "SPK_N", "11": "GND", "12": NC, "13": NC, "14": "AUDIO_LRCLK", "15": "GND", "16": "AUDIO_BCLK",
        "17": "GND",
    }, "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm",
           src="max98357a.pdf p.15 (pins, TQFN), p.17 Table 5: SD_MODE above 1.5 V plays the left channel, low is off, "
               "100 k pull-down inside. p.5: GAIN_SLOT on VDD is 6 dB (5.4 to 6.6), 2.54 Vrms at full scale, 0.8 W into "
               "8 ohm: under the speaker's 1.0 W whatever the firmware plays")
    s.C("10uF 10V", "5V_SYS", fp=C0805, ref="C708", src="max98357a.pdf, supply bypassing: 10 uF and 100 nF at VDD")
    s.C("100nF", "5V_SYS", ref="C709", src="as C708")
    s.part("LS701", "maratus:FS-1340", "FS-1340", {"1": "SPK_N", "2": "SPK_P", "3": "GND", "4": NC},
           "maratus:Speaker_FUET_FS-1340_13x13mm",
           src="fuet_fs-1340.pdf p.3: 8 ohm, 1.0 W, 1.5 W max, 81 dB at 0.1 W and 10 cm, 1050 Hz without baffle. "
               "Turned (+ on OUTN) to keep the tracks short: one speaker sounds the same either way. "
               "CMS-131304-SMT-TR (0.7 W) fits the same lands")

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

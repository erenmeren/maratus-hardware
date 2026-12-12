"""display: panel FFC, panel I/O supply and reset level shifter, backlight boost driver.

Panel: Startek KD040WXFID017, 4.0 inch 480 x 480 IPS, ST7701S, 2-lane MIPI DSI, no touch (owner, 2026-12-12; touch left
V1 on 2026-12-11). Sources (page numbers are PDF page indexes):
- docs/reference/KD040WXFID017.pdf: p.6 drawing (tail, 20 x 0.5 mm, 10.50 wide), p.7 pin table, p.11 ratings
  (VCI 2.5 / 3.3 / 3.6 V, IOVCC 1.65 / 1.8 / 3.3 V, IDD 30 mA typical), p.13 backlight (12 LEDs, 40 mA, VF 18.6 V).
- docs/reference/ST7701S_SPEC_V1.4.pdf p.162: VDDI and VDDA in any order; RESX held low at power-on or a hardware
  reset after it (the firmware's job).
- docs/reference/hirose_fh34.pdf, docs/reference/tlv755p.pdf, docs/reference/sn74lvc1t45.pdf,
  docs/reference/tps61169.pdf, docs/reference/mbr0540.pdf.
Contact side and pin order (p.6, third-angle projection): the tail's contacts face the panel's front and pin 1 is on
the right seen from the front. The tail is longer than the board allows for one fold (its end lands 48.1 mm above the
panel's lower edge, p.6), so it folds twice behind the panel and enters J2 from the north, contacts towards the panel.
J2 is a top-and-bottom-contact connector so the contact side cannot be wrong; with its opening to the north its pad n
takes panel pin 21 - n. Confirm on a sample.
IOVCC is 1.8 V (Startek's typical figure; the 720 x 720 KD040HDFID035 of the same family needs it too), so the panel's
reset comes through a level shifter and TE (1.8 V) only goes to a test pad.
"""
from sch import NC, C0603, C0805

R0603 = "Resistor_SMD:R_0603_1608Metric"
FH34 = "maratus:Hirose_FH34SRJ-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal"


def skip(s, prefix, n):
    """Leaves the references of parts taken off on 2026-12-12 unused, so that the board's fixed tables
    (tools/crit/long.py, p4.py) keep naming the same parts."""
    s.count[prefix] += n


def build(s):
    s.group("Panel FFC J2 - 20-pin 0.5 mm, MIPI DSI, 2 data lanes")
    s.part("J2", "Connector_Generic_MountingPin:Conn_01x20_MountingPin", "FH34SRJ-20S-0.5SH(50)", {
        "1": "GND", "2": "GND", "3": "DSI_D0_N", "4": "DSI_D0_P", "5": "GND", "6": "DSI_CLK_N", "7": "DSI_CLK_P",
        "8": "GND", "9": "DSI_D1_N", "10": "DSI_D1_P", "11": "GND", "12": "LCD_RESX", "13": "LCD_TE",
        "14": "LCD_IOVCC", "15": "3V3", "16": NC, "17": "LED_A", "18": NC, "19": "LED_K", "20": NC, "MP": "GND",
    }, FH34,
        src="KD040WXFID017.pdf p.7: 1 NC, 2 LEDK, 3 NC, 4 LEDA, 5 NC, 6 VDD/VCI, 7 IOVCC, 8 TE, 9 RESET, 10 GND, "
            "11 D1P, 12 D1N, 13 GND, 14 CLP, 15 CLN, 16 GND, 17 D0P, 18 D0N, 19 GND, 20 GND. Pad n = panel pin 21 - n "
            "(J2's opening faces north, the tail folded twice). hirose_fh34.pdf p.3, p.5: FH34SRJ-20S-0.5SH(50), "
            "top and bottom contact, 0.30 mm FPC")
    skip(s, "R", 3)     # R401..R403 were the Newhaven panel's IM0, LANSEL and CSX pull-ups
    s.R("10k", "3V3", "LCD_RST_N",
        src="gpio map: the shifter's input is high while the P4 pin floats (GPIO3 has the pad-JTAG 45k pull-up "
            "after reset, esp32-p4_datasheet_en.pdf p.17 note 5)")
    s.C("4.7uF 10V", "3V3", fp=C0603, src="assumption: panel supply decoupling at J2. KD040WXFID017.pdf p.11: "
                                         "VCI 3.3 V, IDD 30 mA typical")
    s.C("100nF", "3V3")
    s.tp("LCD_TE")
    skip(s, "C", 1)     # C403 was the touch panel's decoupling capacitor
    skip(s, "R", 4)     # R405..R408 were the touch panel's pull-ups

    s.group("Backlight boost U8 - 3V3 to the LED array (18.6 V, 40 mA typical)")
    s.part("U8", "maratus:TPS61169DCK", "TPS61169DCKR", {
        "VIN": "3V3", "CTRL": "LCD_BL_PWM", "SW": "BL_SW", "FB": "LED_K", "GND": "GND",
    }, "Package_TO_SOT_SMD:SOT-353_SC-70-5",
        src="tps61169.pdf p.3 pins, p.5 limits, PWM 5-100 kHz on CTRL. p.9 section 6.3.3: the LED array's minimum "
            "forward voltage above the maximum input voltage (KD040WXFID017.pdf p.13: 18.6 V against 3.3 V)")
    s.part("L401", "Device:L", "4.7uH LPS4018-472ML", {"1": "3V3", "2": "BL_SW"},
           "Inductor_SMD:L_Coilcraft_LPS4018", src="tps61169.pdf p.12 Table 7-2: 1.9 A saturation. Peak about "
                                                   "0.8 A at 3.2 V in, 19.1 V out, 43 mA, 3.76 uH, 0.75 MHz")
    s.part("D401", "Diode:MBR0540", "MBR0540", {"A": "BL_SW", "K": "LED_A"}, "Diode_SMD:D_SOD-123",
           src="mbr0540.pdf p.2: 40 V, 0.5 A average, 1.0 A repetitive peak. tps61169.pdf p.12: breakdown above the "
               "open-LED protection voltage (36-39 V, p.5): 1 V of margin at the 39 V limit")
    s.C("1uF 50V", "LED_A", fp=C0805, src="tps61169.pdf p.11 Figure 7-1, p.13: 1 uF to 4.7 uF. 50 V for open-LED")
    s.C("4.7uF 10V", "3V3", fp=C0603, src="tps61169.pdf p.11 Figure 7-1")
    # ILED = VFB / RSET. 5.1 ohm: 36.9 / 40.0 / 43.1 mA for VFB 188 / 204 / 220 mV. 9.5 mW at 43.1 mA.
    s.R("5.1R 1%", "LED_K", "GND", fp=R0603, src="tps61169.pdf p.9 eq. 1, p.5 VREF. KD040WXFID017.pdf p.13: "
                                                  "backlight 40 mA typical")
    s.R("100k", "LED_A", "GND", src="assumption: discharges the output capacitor after an open-LED shutdown, so "
                                    "plugging the panel back in does not dump up to 39 V into the array")
    # 1k since 2026-12-03: after reset GPIO2 is pad JTAG MTCK with its 45k pull-up on (esp32-p4_datasheet_en.pdf p.17
    # Table 2-1 note 5); against 100k (and the 300k inside CTRL) it sat at about 2.1 V, above CTRL's 1.2 V, so the
    # backlight came on at full current from reset release until firmware took the pin. With 1k: 0.07 V.
    s.R("1k", "LCD_BL_PWM", "GND", src="gpio map: backlight off in reset and boot. esp32-p4_datasheet_en.pdf p.17 note 5 "
                                       "(GPIO2 weak pull-up after reset), p.90 RPU 45k; tps61169.pdf p.5: VL 0.4 V, 300k pull-down")
    s.tp("LED_A")
    s.tp("LED_K")

    s.group("Panel I/O supply U11 - 3V3 to LCD_IOVCC 1.8 V")
    s.part("U11", "Regulator_Linear:TLV75518PDRV", "TLV75518PDRVR", {
        "IN": "3V3", "GND": "GND", "EN": "3V3", "NC": NC, "OUT": "LCD_IOVCC",
    }, "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
        src="tlv755p.pdf p.3 Figure 4-4 and Table 4-1 (DRV): 1 OUT, 2 NC, 3 GND, 4 EN, 5 NC, 6 IN, thermal pad GND; "
            "500 mA, active discharge (P); p.48 DRV0006A: 0.8 mm high at most (it sits under the panel tail's "
            "second run, tools/pcb.py). KD040WXFID017.pdf p.11: IOVCC 1.65 / 1.8 / 3.3 V")
    s.C("1uF", "3V3", src="tlv755p.pdf p.3 (pin table note), p.15: input and output capacitance above 0.47 uF "
                             "effective (CL05A105KA5NQNC: -27 % at 3.3 V, tools/check_transient.py BIAS)")
    s.C("1uF", "LCD_IOVCC")

    s.group("Panel reset level shifter U12 - LCD_RST_N (3.3 V) to LCD_RESX (1.8 V)")
    s.part("U12", "Logic_LevelTranslator:SN74LVC1T45DRL", "SN74LVC1T45DRLR", {
        "VCCA": "3V3", "GND": "GND", "A": "LCD_RST_N", "B": "LCD_RESX", "DIR": "3V3", "VCCB": "LCD_IOVCC",
    }, "Package_TO_SOT_SMD:SOT-563",
        src="sn74lvc1t45.pdf p.2 Table 4-1 (DRL): 1 VCCA, 2 GND, 3 A, 4 B, 5 DIR, 6 VCCB; p.14 Table 7-1: DIR high = "
            "A to B; DIR is referenced to VCCA. Non-inverting: LCD_RESX follows LCD_RST_N. p.28 DRL0006A: 0.6 mm high "
            "at most (under the panel tail)")
    s.C("100nF", "3V3", src="sn74lvc1t45.pdf p.17 section 8.4.1: bypass capacitors on both supplies")
    s.C("100nF", "LCD_IOVCC")

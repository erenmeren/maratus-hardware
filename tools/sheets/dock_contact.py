"""Dock contact board, 42 x 11 mm and a tab: the 2 x 12 pin header for the Core's rear socket, the cable to the
base board, the light line's switch and driver, a thermistor that switches the light off when the Dock gets too hot or the sensor breaks.

Sources (docs/reference/): xfcn_pz254v-12-24p.pdf, jst_ePH.pdf, tps2553.pdf, sn74lvc1t45.pdf, tps3700.pdf, murata_ntc_r44e.pdf.
"""
from sch import NC, C0805, R0402

# The Core's P1 (expansion.py). The light line takes its on signal (V_ACC, the Core's switch U9), its data (GPIO22) and
# the level shifter's 3V3 from the Core, its 5 V from the base board. b9 (GPIO20, ADC1 channel 4) reads the Dock's
# temperature: the Core never drives it. b8 (GPIO12, pull-up in the Core) goes low when U2 limits. USB and the other free GPIO end here.
ROWS = {
    "a": ("GND", "ETH_TX_P", "ETH_TX_N", "GND", "3V3", "ETH_RX_P", "ETH_RX_N", "GND", NC, NC, "DOCK_ID", "GND"),
    "b": ("PATH_A", "PATH_B", NC, NC, NC, NC, NC, "LED_FAULT_N", "DOCK_TEMP", NC, "LIGHT_DATA", "V_ACC"),
}
CABLE = ("5V_LED", "GND", "PATH_A", "PATH_B", "GND", "ETH_TX_P", "ETH_TX_N", "GND", "ETH_RX_P", "ETH_RX_N")


def build(s):
    s.group("Cable to the base board, on the back. Same pin order as J3 there")
    s.part("J1", "Connector_Generic:Conn_01x10", "B10B-PH-K-S", {str(i): n for i, n in enumerate(CABLE, 1)},
           "Connector_JST:JST_PH_B10B-PH-K_1x10_P2.00mm_Vertical", src="jst_ePH.pdf p.1: 2 A per contact with AWG 24")
    s.flag("GND")
    s.group("Pin header into the Core's rear socket P1, contact for contact")
    s.part("P1", "Connector_Generic:Conn_02x12_Row_Letter_First", "PZ254V-12-24P",
           {f"{row}{i}": net for row, nets in ROWS.items() for i, net in enumerate(nets, 1)},
           "maratus:PinHeader_XFCN_PZ254V-12-24P", src="xfcn_pz254v-12-24p.pdf: 3 A per contact, pins 6.0 mm, tails 3.0 mm")
    s.group("Dock identification at a11. The Core supplies a 10 k pull-up to 3V3.")
    s.R("1k", "DOCK_ID", "GND", src="R601 and this 1% resistor establish a nominal 0.30 V at the ID node")

    s.group("Light line's switch: on while the Core gives V_ACC and the Dock is not too hot, limits the average current, C104 delivers the LEDs' pulses")
    s.part("U2", "maratus:TPS2553DBV", "TPS2553DBVR", {
        "IN": "5V_LED", "GND": "GND", "EN": "LED_EN", "~{FAULT}": "LED_FAULT_N", "ILIM": "LED_ILIM", "OUT": "LED_5V",
    }, "Package_TO_SOT_SMD:SOT-23-6", src="tps2553.pdf p.4 pins. FAULT is open drain, the Core's R608 pulls b8 to 3V3")
    s.R("23.2k 1%", "LED_ILIM", "GND", ref="R104", src="tps2553.pdf p.16 equations 1 and 3: 1.02 to 1.21 A")
    s.R("10k", "V_ACC", "LED_EN", ref="R107", src="with R105 half of V_ACC, 2.1 V or more; tps2553.pdf 6.5: on above 1.1 V, off below 0.66 V")
    s.R("10k", "LED_EN", "GND", ref="R105", src="U2 off while the Core's switch is off")
    s.C("10uF 10V", "5V_LED", fp=C0805, ref="C103", src="tps2553.pdf: at least 0.1 uF at IN")
    s.part("C104", "Device:C_Polarized", "470uF 6.3V", {"1": "LED_5V", "2": "GND"}, "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D",
           src="6TPE470MI, 18 mOhm. LEDs that pulse together draw 1.8 A at 1 A average: 0.23 V droop at 4 kHz")

    s.group("Too hot or sensor open: U3 pulls U2's enable low, without software. b9 shows the temperature to the Core. TH101 alone sits at the strip")
    s.part("TH101", "Device:Thermistor_NTC", "10k NTC B3380", {"1": "HEAT_SENSE", "2": "GND"}, R0402,
           src="murata_ntc_r44e.pdf p.9 NCP15XH103F03RC, p.17 table: 1.669 k at 80 C")
    s.R("12k 1%", "3V3", "HEAT_SENSE", ref="R106", src="0.3945 V at 80.8 C nominal, tools/dock_heat.py")
    s.part("U3", "maratus:TPS3700DSE", "TPS3700DSET", {
        "VDD": "3V3", "GND": "GND", "INA+": "HEAT_SENSE", "INB-": "OPEN_SENSE", "OUTA": "LED_EN", "OUTB": "LED_EN",
    }, "maratus:WSON-6_1.5x1.5mm_P0.5mm_Dot", src="tps3700.pdf p.4 pins DSE, p.6: OUTA low below 387 to 400 mV, OUTB low above 396 to 404 mV")
    s.R("634k 1%", "HEAT_SENSE", "OPEN_SENSE", ref="R109", src="OUTB low above 2.94 V at HEAT_SENSE: TH101 open gives 3.25 V, -20 C gives 2.78 V")
    s.R("100k 1%", "OPEN_SENSE", "GND", ref="R110", src="with R109; shifts the hot cut-off by less than 0.1 K")
    s.C("100nF", "HEAT_SENSE", ref="C107", src="tps3700.pdf p.17: filter at the input, the line from TH101 passes the LEDs' supply")
    s.C("100nF", "3V3", ref="C108", src="tps3700.pdf p.4: 0.1 uF at VDD")
    s.R("100k", "HEAT_SENSE", "DOCK_TEMP", ref="R108", src="b9 driven high by mistake moves the cut-off by a few kelvin only, tools/dock_heat.py")
    s.C("100nF", "DOCK_TEMP", ref="C106", src="charge for the ADC's sample")

    s.group("Light line J2 - 5 V addressable LEDs in the Dock's upper edge, data raised to 5 V")
    s.part("J2", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "S3B-PH-SM4-TB", {
        "1": "LED_5V", "2": "LIGHT_DOUT", "3": "GND", "MP": "GND",
    }, "Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal", src="jst_ePH.pdf p.1: 2 A per contact with AWG 24")
    s.part("U1", "Logic_LevelTranslator:SN74LVC1T45DRL", "SN74LVC1T45DRLR", {
        "VCCA": "3V3", "GND": "GND", "A": "LIGHT_DATA", "B": "LIGHT_5V", "DIR": "3V3", "VCCB": "LED_5V",
    }, "Package_TO_SOT_SMD:SOT-563",
           src="sn74lvc1t45.pdf p.2 Table 4-1 (DRL), p.14 Table 7-1: DIR high = A to B. p.1: with the LEDs' supply off both ports are "
               "high impedance, so the P4 does not feed the LEDs")
    s.R("470R", "LIGHT_5V", "LIGHT_DOUT", ref="R102", src="series, 11 mA at 5 V into a short at J2")
    s.R("100k", "LIGHT_DATA", "GND", ref="R103", src="data low while the Core's GPIO22 is an input")
    s.C("100nF", "3V3", ref="C101", src="sn74lvc1t45.pdf p.17 section 8.4.1: bypass capacitors on both supplies")
    s.C("100nF", "LED_5V", ref="C102", src="as C101")
    s.flag("3V3")
    s.flag("V_ACC")
    s.flag("5V_LED")

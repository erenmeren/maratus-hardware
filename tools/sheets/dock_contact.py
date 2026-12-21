"""Rear view solder pads and front spring field of the 38 x 9 mm dock contact board."""
from sch import NC

ROWS = {
    "a": ("GND", "ETH_TX_P", "ETH_TX_N", "GND", "ETH_RX_P", "ETH_RX_N", "GND", NC, NC, "GND"),
    "b": ("PATH_A", "PATH_B", "GND", "DOCK_ID", NC, NC, NC, "GND", NC, "GND"),
}
HARNESS = ("PATH_A", "PATH_B", "GND", "ETH_TX_P", "ETH_TX_N", "GND", "ETH_RX_P", "ETH_RX_N")


def build(s):
    s.group("Back solder lands, wire numbers follow J3 on dock-base")
    s.part("J1", "Connector_Generic:Conn_01x08", "8 wire tail", {str(i): n for i, n in enumerate(HARNESS, 1)},
           "maratus:Dock_Wires", src="Wire 1 and 2 are independent until Core P1")
    s.flag("GND")
    for row, nets in ROWS.items():
        s.group(f"Core P1 row {row}. DNP positions intentionally omit the springs.")
        for i, net in enumerate(nets, 1):
            s.part(f"P{1 if row == 'a' else 2}{i:02d}", "Connector_Generic:Conn_01x01",
                   "BWCD-L5.0W2.0H2.5", {"1": net}, "maratus:BWCD_L5_Pogo", dnp=net == NC,
                   src=f"BAT Wireless p.5. Core P1.{row}{i}, 1.5 A maximum per pin")
    s.group("Dock identification at P1.b4. The Core supplies a 10 k pull-up to 3V3.")
    s.R("1k", "DOCK_ID", "GND", src="R601 and this 1% resistor establish a nominal 0.30 V at the ID node")

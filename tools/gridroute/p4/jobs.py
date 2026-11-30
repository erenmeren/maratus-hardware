"""Writes the maze jobs (jobs.json)."""
import json
P = lambda r, n: {"pad": [r, str(n)]}
NET = {"net": True}
W, E, S, N = (17, 13, 41.5, 28.5), (40, 17, 54, 48), None, (26, 7, 48, 19)
J = []
def job(name, net, a, b, box, w=0.1, via=1.0, layers=("F", "B"), keep=()):
    J.append(dict(name=name, net=net, a=a, b=b, box=list(box), w=w, via=via, layers=list(layers), keep=list(keep)))
# ETH_REFCLK_ALT: pin 25 -> R508.1
job("refclk", "/ETH_REFCLK_ALT", P("U1", 25), P("R508", 1), (36, 18, 57, 34), w=0.1509, via=2.0)
# east and south-east escapes to the test pads in the strip
for name, net, tp in (("tp27", "/p4-core/TP_GPIO27", "TP217"), ("tp26", "/p4-core/TP_GPIO26", "TP216"),
                      ("tp32", "/p4-core/TP_GPIO32", "TP218"), ("tp33", "/p4-core/TP_GPIO33", "TP219"),
                      ("tp36", "/p4-core/TP_GPIO36", "TP208"), ("txd", "/p4-core/UART0_TXD", "TP209"),
                      ("rxd", "/p4-core/UART0_RXD", "TP210")):
    job(name, net, NET, P(tp, 1), E)
job("tp36r", "/p4-core/TP_GPIO36", NET, P("R215", 2), E)
job("vddo4", "/p4-core/VDDO_4", NET, P("TP205", 1), (48, 16, 60, 33), w=0.15)
# north escapes
for name, net, tgt in (("gpio53", "/p4-core/TP_GPIO53", [P("TP220", 1)]), ("u0rxd", "/C5_U0RXD", [P("TP303", 1)]),
                       ("gpio54", "/p4-core/TP_GPIO54", [P("TP221", 1)]),
                       ("c5en", "/C5_EN", [P("TP301", 1), P("R301", 2), P("C303", 1)]),
                       ("wake", "/C5_WAKE", [P("R317", 1), P("TP211", 1)]),
                       ("p4en", "/P4_EN", [P("R213", 2), P("C239", 1), P("R124", 2), P("TP206", 1)])):
    for k, t in enumerate(tgt):
        job(f"{name}{k}", net, NET, t, N)
# west pins to their parts
WEST = [(1, "/p4-core/TP_GPIO1", [("TP212", 1)]), (2, "/LCD_BL_PWM", [("R411", 1)]), (3, "/LCD_RST_N", [("R404", 2)]),
        (4, "/TP_RST_N", [("R407", 2)]), (5, "/TP_INT", [("R408", 2)]), (6, "/BUZZER_PWM", [("R704", 1)]),
        (7, "/I2C0_SDA", [("R406", 2)]), (8, "/I2C0_SCL", [("R405", 2)]),
        (10, "/SERVICE_BTN_N", [("R706", 2), ("C702", 1)]), (11, "/ACC_IO1", [("R604", 2), ("R603", 1)]),
        (12, "/ACC_IO2", [("R606", 2), ("R605", 1)]), (13, "/ACC_INT_N", [("R608", 2), ("R607", 1)]),
        (14, "/ACC_PWR_EN", [("R122", 1)]), (15, "/ACC_PWR_FLT_N", [("R123", 2)]), (16, "/PWR_SRC_ST", [("R116", 2)]),
        (17, "/ACC_ID_ADC", [("C240", 1), ("R602", 2)]), (18, "/VSYS_SENSE", [("R118", 1), ("C241", 1), ("R117", 2)]),
        (19, "/USBC_CC1_SENSE", [("R104", 1), ("C242", 1)]), (20, "/USBC_CC2_SENSE", [("R106", 1), ("C243", 1)]),
        (22, "/p4-core/TP_GPIO20", [("TP213", 1)]), (23, "/p4-core/TP_GPIO21", [("TP214", 1)]),
        (24, "/p4-core/TP_GPIO22", [("TP215", 1)])]
for pin, net, parts in WEST:
    for k, (r, n) in enumerate(parts):
        job(f"w{pin}_{k}", net, P("U1", pin) if k == 0 else NET, P(r, n), W)
json.dump(J, open("jobs.json", "w"), indent=0)
print(len(J), "jobs")

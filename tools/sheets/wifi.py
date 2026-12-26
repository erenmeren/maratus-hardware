"""wifi: ESP32-C5-WROOM-1U-N16R8 (external antenna) as ESP-Hosted SDIO slave, SDIO pull-ups, C5 control lines.

Sources (docs/reference/): esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf p.16-19 (straps, boot mode),
ESP32_P4X_C5_Function_EV_board-2.0-schematics.pdf p.5 (Espressif P4X + C5 reference: 10 uF + 0.1 uF,
EN 10k + 1 uF, 51k on CMD and D0-D3, GPIO25 left open), design-spec.md section 5.
Module pad nets come from hardware/inputs/maratus-core-c5-pin-map.csv.
N16R8: 16 MB flash, 8 MB PSRAM. All modules of the series share package and pads (datasheet PDF p.4 Table 1-2); in a module
with PSRAM pad 19 (GPIO15) is the PSRAM's chip select (PDF p.15 Table 3-2 note 3), so it stays unconnected.
Antenna: the module's connector takes U.FL / I-PEX MHF I plugs (same datasheet, p.52). The antenna is not on the
board: Taoglas FXP830.07.0100C stuck inside the housing (docs/reference/FXP830.07.0100C.pdf).
"""
import csv

from sch import ROOT, C0805

SDIO = ("SDIO_CLK", "SDIO_CMD", "SDIO_D0", "SDIO_D1", "SDIO_D2", "SDIO_D3")


def build(s):
    with open(ROOT / "hardware" / "inputs" / "maratus-core-c5-pin-map.csv", newline="") as f:
        # the six SDIO pads sit behind a series resistor, so their pad-side net is NAME_C5
        pads = {r[0]: r[2] + "_C5" if r[2] in SDIO else r[2] for r in list(csv.reader(f))[1:]}
    # R317 (0R in the host wake-up line C5 GPIO2 -> P4 GPIO0) was taken off on 2026-12-14 (out/replan/maps/blocks.md
    # section 6): the line is unused since the P4 does not sleep (design-spec 11 item 12) and the link terminated
    # nothing. Its copper stays: C5_WAKE runs from the module's pad 4 to the P4's pad 104 directly, as on
    # ESP32_P4X_C5_Function_EV_board-2.0-schematics.pdf p.5 (C5_IO2, P4_WAKEUP_C5; ESP-Hosted docs/features/power-save.md:
    # coprocessor output to an RTC-capable host input, active high). No pull fitted: MTMS is a strapping pin (C5
    # datasheet p.16 Table 4-1). Its test pad is TP307 here; the P4 side's TP211 went.
    s.retire("R317", "C304")

    s.group("U2 ESP32-C5-WROOM-1U-N16R8 - pad nets from maratus-core-c5-pin-map.csv")
    s.part("U2", "PCM_Espressif:ESP32-C5-WROOM-1U", "ESP32-C5-WROOM-1U-N16R8", pads, "PCM_Espressif:ESP32-C5-WROOM-1U",
           src="Espressif KiCad library symbol; pin map checked by tools/check_pinmap.py")
    s.C("10uF 10V", "3V3", fp=C0805, src="P4X-C5 EV board p.5 C1; design-spec 5")
    s.C("100nF", "3V3", src="P4X-C5 EV board p.5 C2")
    s.R("10k", "3V3", "C5_EN", src="P4X-C5 EV board p.5 R4")
    s.C("1uF", "C5_EN", src="P4X-C5 EV board p.5 C8")

    s.group("U2 ESP32-C5-WROOM-1U-N16R8 - SDIO: series footprints (0R, tune on the prototype), 51k pull-ups on all six lines")
    for net in SDIO:
        s.R("0R", net, net + "_C5", src="design-spec 5: series resistor footprint on all six lines")
    for net in SDIO[1:]:
        s.R("51k 1%", "3V3", net + "_C5", src="P4X-C5 EV board p.5 R1/R3/R5/R6/R11; CLK fitted separately per C5 HDG")
    s.R("51k 1%", "SDIO_CLK_C5", "3V3", ref="R318", src="C5 HDG SDIO pull-up on CLK")

    s.group("U2 ESP32-C5-WROOM-1U-N16R8 - SDIO standard timing, GPIO25=1 and MTDI=0")
    for net in ("C5_STRAP_GPIO25", "C5_STRAP_MTDI"):
        s.R("10k", "3V3", net, dnp=net.endswith("MTDI"), src="C5 datasheet p.18 Table 4-4: SDIO sampling/driving edge")
        s.R("10k", net, "GND", dnp=net.endswith("GPIO25"))
    for net in ("C5_EN", "C5_BOOT", "C5_U0RXD", "C5_U0TXD", "C5_STRAP_GPIO27", "C5_STRAP_GPIO26", "C5_WAKE"):
        s.tp(net)

    s.group("C5 brownout and delayed release. P4 GPIO45 must operate open-drain.")
    s.part("U16", "maratus:TLV803EA29DBZ", "TLV803EA29DBZR", {
        "VDD": "3V3", "GND": "GND", "~{RESET}": "C5_SUP_RESET_N",
    }, "Package_TO_SOT_SMD:SOT-23", src="TI TLV803E Table 6-1 DBZ. Independent clamp during 3V3 ramp.")
    s.R("470R", "C5_SUP_RESET_N", "C5_EN", ref="R319")
    s.C("100nF", "3V3", ref="C305")

    s.group("3V3 bulk at the module and regulator for TX load steps")
    for ref in ("C306", "C307", "C308"):
        s.C("22uF 25V", "3V3", ref=ref, fp=C0805, src="TPS62130 Table 9-2. Verify total biased capacitance and inrush.")
    for ref in ("C309", "C310"):
        s.C("100nF", "3V3", ref=ref, src="High-frequency local bypass beside the C5 bulk branches C306 and C307")

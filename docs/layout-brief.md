# Maratus Core: layout rules and where the board stands

The rules the Core board is laid out to, with their sources, and the figures of the board of 2026-12-20 against
each. `python3 tools/check_layout.py` measures them on the board file and writes `reports/layout.rpt`:
170 PASS, 0 FAIL, 12 EXCEPTION on 2026-12-20.

The board is a generated draft. No hardware or layout engineer has reviewed it, nothing is built and nothing is
measured. The checks say that the board is connected as the schematic says, meets its own clearances and meets
the rules below except where an exception is named. They are calculations: they prove nothing about signal
integrity, power integrity or EMC on a real board.

## The board

- 74.0 x 72.0 mm, with a 12.0 x 1.2 mm tab on the bottom edge for the USB-C receptacle J1 and a 6.4 x 3.7 mm tab
  at the top left for the user key's switch. Five M2 screw holes.
- Parts on the top side. The back carries only the 20 rear contacts P1 (Mill-Max 1942 flat targets, through-hole),
  the user key SW701 (C&K KMR231G) and its ESD diode D703.
- Six layers, JLCPCB JLC06121H-3313, 1.2 mm nominal:

  | Layer | Use |
  | --- | --- |
  | F.Cu | parts, signals |
  | In1.Cu | ground |
  | In2.Cu | inner signal layer, scripted lines only |
  | In3.Cu | ground |
  | In4.Cu | 3V3, with the area of the P4's core supply VDD_HP under the chip |
  | B.Cu | signals; its reference is In4.Cu |

- Rules: 0.09 mm clearance, 0.1 mm tracks, 0.4 / 0.2 mm vias; power nets 0.2 mm tracks and 0.45 / 0.2 mm vias.
  Through vias only: a line that goes from F.Cu to In2.Cu leaves about 0.6 mm of barrel below In2.Cu as a stub.
- The critical nets are placed and drawn by script and locked (`tools/critical.py`, one module per group in
  `tools/crit/`, the P4's own ring of parts in `tools/ring.py`); Freerouting joins the rest on F.Cu and B.Cu.
  2084 of the 2325 track segments and all 519 vias are scripted.
- The schematic is generated from `tools/sheets/*.py`, the pin assignment is in `hardware/inputs/*.csv`, the
  mechanical numbers are in `tools/mech.py`.

## Stack-up and impedance

Widths from JLCPCB's impedance calculator for the stack-up (`docs/reference/jlcpcb_impedance_JLC06121H-3313.png`
for In2.Cu, `jlcpcb_impedance_JLC04121H-3313.png` for the outer layers, which have the same prepreg).
`tools/check_impedance.py` is a second opinion, a 2D field calculation with an assumed solder mask.

| Target | F.Cu, B.Cu | In2.Cu | `check_impedance` (outer / In2.Cu) |
| --- | --- | --- | --- |
| 50 ohm single-ended (SDIO) | 0.1509 mm | 0.1349 mm | 50.6 / 48.5 ohm |
| 90 ohm pair (USB) | 0.1356 mm, gap 0.1501 mm | not used | 91.0 ohm |
| 100 ohm pair (DSI, Ethernet) | 0.1041 mm, gap 0.1501 mm | 0.1082 mm, gap 0.1999 mm | 101.0 / 97.7 ohm |

JLCPCB's limits for multilayer boards with 1 oz copper, read from its pages on 2026-11-16, against the board's
rules:

| Board's rule | JLCPCB's page | Note |
| --- | --- | --- |
| 0.09 mm clearance, 0.1 mm tracks | 0.09 / 0.09 mm | At the limit everywhere, not only at the P4. |
| 0.4 / 0.2 mm vias | a 0.2 mm hole with a via under 0.45 mm costs more | 431 of the board's 519 vias; the other 88 are 0.45 / 0.2 mm. |
| 0.15 mm hole clearance | 0.2 mm via hole to track | Below the page's value. Set for the USB4105 land pattern (0.19 mm from its signal pads to the locating holes). |
| 0.1 mm copper to edge at J1 | 0.2 mm | Below the page's value: the receptacle's shell pads at the tab's edge. |
| Vias in pads (some of the P4's capacitors) | filled and capped vias are the default for six layers and above | |

## Rules from Espressif's guide

Source: Espressif, ESP Hardware Design Guidelines for the ESP32-P4, section "PCB Layout Design"
(`docs/reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf`, PDF pages 23 to 28; the same text is at
docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html).
Lengths are pin to pin. 1 mil = 0.0254 mm.

| Group | Nets | Espressif's rule | The board, 2026-12-20 |
| --- | --- | --- | --- |
| MIPI DSI, P4 to J2 | `DSI_CLK_P/N`, `DSI_D0_P/N`, `DSI_D1_P/N` | 100 ohm differential, +/-10 %. Within a pair 10 mil, between pairs 30 mil. Ground reference without a break. Ground copper round the pairs or 2W between them, 3W to other fast signals. A pair of ground return vias at every layer change. | 1562 mil (39.68 mm) on each of the six lines, 0 mil apart. 30.1 to 38.1 mm of each line on In2.Cu between the two ground planes; 2 vias a line, a ground via within 1.0 mm of each. |
| USB to the USB-C receptacle and to the rear contacts | `USBC_DP/DN`, `ACC_USB_DP/DN` and their connector-side nets | 90 ohm differential, +/-10 %, in parallel, equal lengths. As few vias as possible, ground return vias at each. Ground reference without a break, ground copper round the pair. | From the series resistors to the receptacle 53.03 mm, from the P4 to the rear contacts 56.16 mm, 0 mil within each pair; the short part from the P4 to the series resistors (1.89 and 1.23 mm) has 26 mil between its lines (project limit 50 mil). On F.Cu all the way, no via. |
| SDIO, P4 to the C5 module | `SDIO_CLK`, `SDIO_CMD`, `SDIO_D0` to `D3`, and the same names with `_C5` on the module's side of the series parts | 50 ohm, +/-10 %. Command and data within +/-50 mil of the clock. Whole run ideally within 2000 mil. Ground reference without a break; ground copper round the clock. For multi-layer boards: to an inner layer through vias right after the chip. | 1409 to 1459 mil, within -22 to +29 mil of the clock. 2 vias a line, 24.6 to 29.2 mm of each on In2.Cu. Ground copper on both sides of the clock for 80 % of its 30.5 mm. One ground via at each signal via, not a pair; none within 1.0 mm of one via of `SDIO_D3` (exception). |
| 40 MHz crystal | `XTAL_P`, `XTAL_N`, `XTAL_P_X`, `XTAL_N_X` | Crystal at least 4.5 mm from the clock pin. No vias on the clock traces. Complete ground plane, ground vias round the trace, no signal under the crystal, no large inductor near it. | Crystal's edge 4.55 mm from pins 99 and 100. No via on a crystal net. Nothing of another net within 0.3 mm of the crystal nets outside the chip's pin row. |
| P4 supplies | `VDD_HP`, `VDD_LDO`, `VDD_DCDCC`, 3V3 and the others | 3V3 main supply 25 mil. `VDD_HP_0` to `_3`, `VDD_LDO`, `VDD_DCDCC` 20 mil; the others 10 mil. Star routing. 10 uF at each entry, 0.1 uF a pin. | 3V3 is a plane and `VDD_HP` an area on In4.Cu. Tracks into the pads are 0.2 mm, the widest that enters a 0.2 mm pad at 0.35 mm pitch. 39 capacitors; every supply pin but pin 51 has one of 1 uF or more on its own line with no via, 0.56 to 1.71 mm of copper away (pin 74: 3.19 mm). Four pins and three regulator links are exceptions. |
| Core DCDC | `VDD_HP_SW`, `FB_DCDC`, `EN_DCDC` and the converter's parts | Converter close to the chip; input, output and feedback loops as short as possible. | In the P4's ring, north of the chip. Input loop 3.9 mm2. The feed into the `VDD_HP` area drops 18.1 mV at 1.16 A (`reports/power.rpt`). |

## Rules from the PHY's data sheet

Source: `docs/reference/IP101G_preliminary_datasheet_lcsc.pdf`, p.55, section 6.

| Group | Nets | Rule | The board, 2026-12-20 |
| --- | --- | --- | --- |
| RMII and its clock | `RMII_REF_CLK`, `RMII_TXD0/1`, `RMII_TX_EN`, `RMII_RXD0/1`, `RMII_CRS_DV`, `PHY_CLKO` | Clock trace to the PHY as long as the clock trace to the MAC. Guard traces at the clock. No signal parallel to the clock. Ground plane without a gap. | The clock's two branches are 40.75 mm each. Data lines 12.00 to 38.84 mm. Not met in full: the lines run on B.Cu over the 3V3 plane, not over ground (In2.Cu north of the P4 carries SDIO); the clock has ground guards along three stretches, but for 7.1 mm the PHY's reset line and for 5.0 mm `RMII_TX_EN` run beside it with 0.1 mm between; three exceptions on `RMII_TXD0` and `RMII_TXD1`. |
| Ethernet pairs, PHY to the rear contacts | `ETH_TX_P/N`, `ETH_RX_P/N` | As short as possible. Termination resistors at the PHY's pins. Three times the spacing to other traces. Vias only close to the device. | TX 64.25 mm, RX 68.90 mm, 0 mil within each pair, 49.3 to 57.0 mm of each line on In2.Cu between the two ground planes, 2 vias a line, each within 6 mm of the PHY or of an ESD array. The data sheet states no impedance; 100 ohm is used (the transformer is in the Dock). |

## The project's own rules

Where neither source gives a figure, the project set one. `tools/check_layout.py` names the source of each rule in
its report.

| Rule | Figure | The board, 2026-12-20 |
| --- | --- | --- |
| Ground via beside each via of a fast line (G4) | within 1.0 mm | met except at four lines (exceptions) |
| Reference copper under a fast line (G5) | no gap over 0.5 mm | met except `RMII_TXD1`, 0.80 mm (exception) |
| The autorouter stays off In2.Cu and adds little to a fast net (G6, G7) | no track; at most 1.0 mm | met; 0.87 mm at most |
| Nothing on the back but the contacts, the key and its diode (G8) | | met |
| Each P4 supply pin's capacitors by copper length, no via (V5) | 1.5 to 3.5 mm by capacitor | 18 pins met, 4 exceptions |
| Link from each of the P4's regulator outputs to the pin it feeds (V8) | 10.0 mm, 2 vias | 1 met, 3 exceptions |
| First ESD clamp at each rear contact of a fast line (E4, U4) | 5.0 mm of copper, no via before it | 2.74 to 2.81 mm |
| Neighbours of the crystal nets (X6) | nothing of another net within 0.3 mm | met for both crystals |

## The twelve exceptions

Each is in `EXCEPTIONS` of `tools/check_layout.py` with its reason, and in `README.md` as a table.

- G4, ground via further than 1.0 mm: `SDIO_D3` (1.39 mm), `RMII_TXD0` (1.46 mm), `RMII_TXD1` (1.49 mm), all at
  vias under the chip; `ETH_REFCLK_ALT`, a line that carries no signal in operation (R508 is not fitted).
- G5, a 0.80 mm gap in the 3V3 plane under `RMII_TXD1` on B.Cu.
- V5, capacitors further away than the limit or behind vias: U1 pins 30, 51, 75 and 91. Pin 51 has no capacitor
  without a via.
- V8, regulator links over 10.0 mm: pin 71 to 30 (17.53 mm; the pins lie 10.65 mm apart), pin 72 to 59
  (10.75 mm), pin 73 to 41 (14.39 mm).

## Fixed by the housing

`tools/mech.py` gives the numbers. Fixed: the board outline and its five screw holes; the USB-C receptacle J1 on
its tab in the middle of the bottom edge; the panel connector J2 (Hirose FH34SRJ-20S-0.5SH for the Startek
KD040WXFID017, opening to the north) on the line of the panel's tail, which folds twice, and the strip under the
tail's stiffener where no part may stand; the rear contacts P1; the buzzer behind its sound holes; the user key
SW701 on its tab; part heights under the panel. The C5 module's U.FL connector has to reach the flex antenna on
the housing floor.

## What only a built board can show

The panel's init sequence and the twice-folded tail, Wi-Fi range with the flex antenna, Ethernet and high-speed
USB through spring contacts, the RMII lines over the supply plane, both crystals' frequencies with the calculated
load capacitors, the supplies' noise and load steps, the buzzer next to the magnets, V_ACC at 0.5 A, heat in the
closed body. EMC has not been looked at.

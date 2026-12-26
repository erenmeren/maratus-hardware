# Rev E · Review of PCB layout and fabrication

26 December 2026 · Core E5, Dock base board and contact board E10 · [Verified PCB hashes](../reports/rev-e/boards.sha256) · [Pin and track measurements](../reports/rev-e/checks.txt) · [Layout report](../reports/rev-e/layout.txt)

## Boards and source files

| Board | Target build | References |
|---|---|---|
| Core | JLC08121H-3313, 8 layers, 1.2 mm | F.Cu, In1 GND, In2 signals, In3 GND, In4 3V3, PHY_3V3 and VDD_HP, In5 3V3, branches of MIPI and PHY_3V3, In6 GND, B.Cu |
| Dock base board | JLC04161H-3313, 4 layers, 1.6 mm | F.Cu parts, areas of 9 V and 5.1 V, In1 GND, In2 GND, B.Cu |
| Contact board | 2 layers, 1.6 mm | Short connections and ground fill on both faces |

The nominal dielectric between the Core's outer faces and the GND next to them is 0.0994 mm. RMII's return current on the bottom face uses In6, the inner signal layer uses In1 and In3. The designed stack-up has to be confirmed in the order. If the factory changes a layer, the dielectric, the copper thickness or the etch compensation, calculate the cross-sections again. The old six-layer supplier files that exist do not describe this board.

Under [tools/layout](../tools/layout) every board has three inputs. `.outline` keeps the bare board, the mechanical items and the fixed zone borders. `.place` gives the parts, their sides and angles. `.routes` defines the straight pieces and vias of named nets in mm. The [generator script](../tools/revd_board.py) takes the footprints from the libraries and the pins' nets from the new netlist. The Dock base board's power zones are in the script. For a new net its path has to be described too. The [comparison script](../tools/verify_revd.py) compares the records of position, angle, side, track and via with the saved PCB. Examine changes in the board outlines, the zones and the built-in mechanical items separately.

## Makers' guides and the measured geometry

Read the binding document and its version together with the purpose of each row. The basis is [Espressif's P4 PCB guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) with its [local copy](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf), the [C5 module](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [IP101G R01 §6](reference/IP101G_preliminary_datasheet_lcsc.pdf) and [Würth's internal schematic](reference/wurth_7499010121A.pdf). Bear in mind that the IP101G document is a preliminary version. One mil is 0.0254 mm.

| Group | Target and its source | Finding in Rev E |
|---|---|---|
| MIPI DSI | Espressif 100 Ω ±10 %, 10 mil within a pair, 30 mil between pairs | The copper totals of the six lines are 39.6770–39.8448 mm. Because of the layer change and different shares on the outer layer, the delay has to be tested separately |
| SDIO | Espressif 50 Ω ±10 %, ±50 mil against the clock, preferably within 2000 mil | CLK 1430 mil, largest differences +29 mil and −22 mil. See the report for the ends compared, series pads included |
| USB | Espressif 90 Ω ±10 %, equal lengths and an unbroken return | ACC_USB 57.21 / 56.09 mm, a difference of 44 mil. Total copper of the service D± is 54.43 / 54.28 mm. The separate sections differ by 27 mil at most. Rule U5 finds a difference of 25.8 mil for each of the plug orientations A and B. The 50 mil limit of the screen is the project's own. The real end-to-end paths in both plug orientations and the switch have to be measured |
| Crystal | Espressif at least 4.5 mm for the P4, no via in the clock track, six GND | 4.55 mm between Y1 and U1.99/100, zero vias in the clock track. R205 became a [Yageo 0201 link](reference/yageo_rc0201jr-070rl.pdf). The screen of 0.30 mm round it is a project target |
| RMII | IC Plus: match the clock paths, protect the clock | 40.71 and 40.75 mm from R506's output to MAC and PHY. The 188.48 mm of copper of the seven lines are 0.152 mm wide on F/B. Timing and ringing have to be measured between U7's output and U1's input |
| Ethernet MDI | IC Plus: termination close by, separation and few layer changes. The system target is 100 Ω differential | Core TX 64.87 / 64.02 mm, RX 69.04 mm. Contact board TX 13.61 / 12.71 mm, RX 9.36 / 9.02 mm. Base board TX 23.94 mm, RX 25.11 mm. The largest difference within a pair is 0.9 mm, the project's limit is 1 mm per board. Cable, socket and pads are not in these totals |
| P4 supply | Espressif: 3V3 main path 25 mil. VDD_HP main paths, VDD_LDO and VDD_DCDCC 20 mil. The LP, IO, BAT and ANA paths it names 10 mil | The **open review** goes on. At the exits below the maker's recommendation cannot be called fully met |

### Narrow sections in the supply tracks

By the [measurement](../reports/rev-e/checks.txt) the copper at the exits of pads U1.26, 54 and 91 widened from 0.254 mm to 0.298 mm. The exits of U1.75, 76 and 77 are 0.254 mm. 20 mil = 0.508 mm. The pads are 0.20 mm, their pitch is 0.35 mm. A 0.508 mm track from the centre leaves 0.350 − 0.100 − 0.254 = −0.004 mm to the edge of the pad beside it. Another layer does not change this clearance.

The exits of U1.26, 54 and 91 reach 0.508 mm where there is room. U1.76 is fed both by the via inside and by C249 outside. The narrowest place of C249's branch went from 0.170 mm to 0.215 mm. VDD_HP's main horizontal parts on B.Cu and In2.Cu are 0.64 mm. Between the vias of C249 and U1.76 there are additional connections of 0.46 and 0.56 mm on B.Cu. U1.75's exit widens near C247 to 0.30 and 0.508 mm, U1.77's exit after its bend to 0.33 and 0.508 mm. The maker's review of these six exits is open, above all of the inputs VDD_LDO and VDD_DCDCC.

For PHY_3V3, C510 with 22 µF stands at U17's output. It goes to U7 over In4 and, in branches 0.275 to 0.37 mm wide on In5, to the P4's U1.62 and U1.96. C220 and C232 are the local 100 nF bypass parts directly at these pins. The borders of the two supply zones are not used as a return reference for fast lines. Examine the continuity of the local GND again with the final fabrication stack-up.

### V5, closed, and V8, still open

The [source script](../tools/check_layout.py) and the [measurements](../reports/rev-e/layout.txt) name the source of every target. The numerical distances of V5 and V8 are project targets. Missing or broken lines do not count as exceptions. The [test with damaged copies](../reports/rev-e/negative.txt) tries this for C231, C248, VDD_MIPI and VDD_FLASH.

| Rule | Place | Copper distance and deviation | To look at on the prototype |
|---|---|---|---|
| V5 passed | U1.75 VDD_LDO | C247 0.55 mm, C226 2.47 mm and the 10 µF C248 2.89 mm. The targets from pad to pad are 1.5 / 2.5 / 3 mm in this order, directly on F.Cu with zero layer changes | Measurement at C247, C248 and C230 under simultaneous load of flash, PSRAM, SDIO and DSI |
| V8 open | U1.71 → 30 VDD_FLASH | The 10 mm target is between pad centres. The straight lower limit is 10.65 mm. The path went from 13.00 mm to 11.32 mm. Two shared vias, with the B.Cu and In2.Cu branches in parallel | Voltages and ringing at C222, C209 and U3.8 while the flash is read |

C248's earlier connection was 5.04 mm over the plane with two vias. The new power pad is connected to the 3V3 plane as well. The direct line from the pin to the capacitor passes no via. The 3.78 mm measured between pad centres and the 2.89 mm between pads are different measures. The part of the shared branch to C226 and C248 between two GND pads is 0.10 mm wide. The power pads of C247 and C248 have connections of their own to the plane. This narrow branch and the real return inductance have to be examined on the prototype.

When C248 moved, the straight distance of the nearest part of ≥1 µF to U1.85 went from 1.83 mm to 3.76 mm. This pin's own C230, 100 nF, is connected with 0.56 mm of copper from pad to pad. U1.76's straight distance to C227 went from 3.14 mm to 3.35 mm. The copper, 2.69 mm, is inside the 3 mm target. R214 was moved. RMII_TXD1 is 17.67 mm from end to end, and the short gaps in its reference plane went from 1.16 mm to 1.46 mm in total. No single break exceeds the project's limit of 0.5 mm.

V8a checks each FLASH branch with the other left out. The earlier condition of 9.8 mm of wide copper would exceed the new total of 9.639 mm between the two vias. The new check looks in each branch for a width of 1.10 mm over at least 90 %, a narrower part of 0.91 mm at most, a branch of at least 0.38 mm and a pad exit of 0.19 mm. Each branch has 8.739 mm of wide section. Both paths have to use the same two vias and must not exceed 11.32 mm. These limits were set to catch a step back from the final drawing. The 10 mm project target of V8 and its open result stay.

Six of Rev C's seven exceptions are closed. The supply paths PSRAM 72→59 and MIPI 73→41 are 9.65 and 9.96 mm. The [DC comparison](../reports/rev-e/README.md#flash-supply) and the [prototype plan](rev-e-bringup.md) give the scope of the tests.

## Impedance and fabrication

The [independent two-dimensional solution](../reports/rev-e/sections.txt) solves the field in a straight cross-section with steps of 5 and 2.5 µm. The [second calculation](../reports/rev-e/impedance.txt) uses a different mesh and another approach to the mask. The ranges below are examples of sensitivity, with the dielectric ±10 %, Dk ±5 % and the track width ±10 µm changed together. Do not use them as a supplier's tolerance.

| Cross-section | Width / gap mm | Nominal Ω | Example range Ω |
|---|---|---|---|
| Core USB outer | 0.1356 / 0.1502 | 93.75 | 84.29–102.94 |
| Core SDIO outer | 0.1509 | 51.87 | 46.24–57.47 |
| Core SDIO In2 | 0.108 | 49.71 | 43.91–55.51 |
| DSI and MDI In2 | 0.100 / 0.208 | 97.05 | 86.41–107.49 |
| RMII outer | 0.152 | 51.69 | 46.08–57.27 |
| Dock MDI outer | 0.136 / 0.164 | 95.11 | 85.52–104.44 |

Under some conditions the target is exceeded. The [openEMS solution](../reports/rev-e/em.txt) covers two small transitions. Its [inputs](../reports/rev-e/model-inputs.txt) equal the final board. For the whole channel with the real vias, cable, ESD parts, solder mask and sockets ask for a coupon, TDR and an eye diagram.

- The locating holes of the [GCT USB4105](reference/GCT_USB4105_drawing.pdf) are Ø0.65 mm. The ground pads A1, A12, B1 and B12 kept their centres and their size of 0.60 × 1.15 mm and got corners with a radius of 0.24 mm. For the earlier clearance of 0.1944 mm the [additional 0.20 mm screen](../reports/rev-e/dfm.txt) is clean on all three boards. Have the factory confirm the hole's finished diameter, the mask and the solderability.
- On the Core 233 and on the Dock base board 4 via centres lie in SMD pads. Planar resin filling and copper capping, via diameter, stencil and surface finish have to be agreed [with the factory](https://jlcpcb.com/capabilities/pcb-capabilities). An open via can draw the solder away.
- Check the centre, latch and angle of the Core's J2, both USB-C shells and the overhangs of RJ45 and JST with real samples. For shell, antenna, reversed FPC contact, lever clearance and tolerances the [mechanical report](../reports/rev-e/mechanical.txt) is the starting point.
- The [screen of physical pads](../reports/rev-e/factory.txt) counts split thermal pads with the same number separately. Under JLCPCB's general SMD size of 0.25 mm there are 202 pads on the Core and none on the Dock's boards. Some are the 0.20 mm terminals of the P4's package with its 0.35 mm pitch. Widening these shapes can spoil the clearance. Ask the [factory](https://jlcpcb.com/capabilities/pcb-capabilities) to approve narrow pads, mask, 0201 placement and [via filling and capping](https://jlcpcb.com/help/article/via-in-pad-pofv-guide).
- For the Core and the Dock base board the [Standard PCBA conditions](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) apply. The two Dock boards are ordered on one panel with its rails and fiducials ready (82.6 × 71.7 mm). The [fabrication instructions](../reports/rev-e/FABRICATION.md) give the sizes of the single boards, the layers to be made and the coupon's targets.

## Assembly and copper review for Rev E

- **Contact board.** 42 mm wide, with an 11 mm wide tab upwards on the right, 42.0 × 34.4 mm in total. On the front the 2 × 12 header P1; on the back the cable header J1; on the tab the light line's supply and driver: U1, U2, J2, R102–R105, C101–C104, and the thermistor TH101 beside J2; in one row between the header's pins and the lower edge the heat cut-off U3 with R106, R108–R110 and C106–C108, further R101 and R107. The line HEAT_SENSE has 100 nF at U3 (C107), because it runs past the LEDs' supply. J2's mouth faces the end of the tab. The LED current goes in areas from J1 to U2 and J2; the [copper loss](../reports/rev-e/dock-paths.txt) is in the report. Four M2 screws fix it to the shell from behind, and the pins go through the 24 holes of the shell. Turned the wrong way round, the screw holes miss by up to 7.57 mm. The [geometric test](../reports/rev-e/keying.txt) does not cover shrinkage of the print or assembly by force.
- **Dock base board.** L-shaped, 46.2 × 53.7 mm. USB-C under the cover, RJ45 in the rear wall. A [project rule](../hardware/dock-base/maratus-dock-base.kicad_dru) of 0.50 mm on four layers applies between CHASSIS and other copper. The [clearances of the final board](../reports/rev-e/revision.txt), filled zones included, are at least 0.500 mm on four layers. All SMD parts are on the front. Two equal converter cells (U9 with L1, U10 with L2) follow [TI's layout example](reference/tps62933.pdf) (p. 41): 100 nF and 22 µF beside the input, a short switching area. The input switch U11 stands between J1 and the cells, C131 at its input pin, its input and output copper in areas on both outer layers ([TI's layout](reference/tps25947.pdf), p. 62 and 63). Check the orientation of U8, U9, U10, U11, D1 and J1 in the preview. The M2 holes are at (2.4 / 2.4), (13.2 / 2.4), (18.0 / 50.5) and (43.3 / 27.6) mm.
- **Core.** TP501 and TP502 are Ø1 mm pads at (54.10 / 35.60) and (54.10 / 37.80) mm. From TP501's centre to U17.5 it is 2.48 mm. The condition of filling and capping stays for the via in TP502's centre. VDD_FLASH's geometry has not changed.
- **Core, edges and holes.** The board is 74.0 × 73.2 mm without tabs. The corner radius is 2 mm at the top and 5 mm at the bottom. The M2 holes are at (3.5 / 10.5), (70.5 / 10.5), (3.5 / 68.5) and (70.5 / 68.5) mm. J1 is at (37.0 / 70.315) mm. Its mouth passes the bottom edge by 0.79 mm and is 0.6 mm inside the body's outer face. SW701 is at (11.707 / 2.023) mm; the C5's three service lines go round under it.
- **Core, speaker.** LS701 is at (14.60 / 64.70) mm. Under it are four slots for the air, 1.6 × 2.4 mm. FUET gives no pad dimensions; the pads come from the drawing of the CMS-131304-SMT-TR with the same body. U19 is at (9.50 / 54.60) mm. Its supply comes on B.Cu, C708 10 µF and C709 100 nF are beside U19. The speaker lines are 0.5 mm wide and on F.Cu. The four sound lines come down from the P4's GPIO 5–8 on B.Cu and short pieces of In2.Cu.
- **Core, rear socket.** P1, a 2 × 12 socket, is on the back at (37.0 / 61.5) mm and is soldered by hand. J1's data pair passes between the two middle columns. The free GPIO have 100 Ω series resistors and the ESD arrays D606 and D607. When the Core is pressed onto the Dock, the board bends towards the screen. In the [calculation](../tools/board_bend.py) the USB-C shell rests on its seat after 0.15 mm and holds the board.

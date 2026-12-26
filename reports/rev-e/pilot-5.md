# Maratus • Fabrication check for five sets

**The file to give the factory for the quotation and the CAM review** is `out/fab/maratus-rev-e10-5sets.zip`. Five Cores and five Dock panels (each with one base board and one contact board): Core E5, base board and contact board E10. The [fabrication instructions](FABRICATION.md) and the [order notes](CAM.md) are written for this order. Fabrication must not start without the factory's confirmation.

## 1. What the order holds

| Single board | Final quantity | SMT per board | SMT in total | Work that follows |
|---|---:|---|---:|---|
| Core | 5 | 232 front | 1,160 | Back: D703, SW701 and the socket P1 |
| Dock panel (base board and contact board) | 5 | 67 top | 335 | Separate at the tabs, file the edge; J2, J3, J1K, P1K by hand |

- Open the archive. Each job uses only its own Gerber ZIP file. In the two assembly jobs BOM and CPL are for one Core and one panel. Do not multiply the unit lists by five again. [JLCPCB](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq) can reach its minimum processing size with process rails. Have the finished size of the panel, 82.6 × 71.7 mm, and the total of five pieces confirmed in writing.
- At JLCPCB upload `…-cpl-jlcpcb.csv` as placement file, anywhere else `…-cpl.csv`. The first has the angles and centres of JLCPCB's part library ([table](../../hardware/inputs/jlcpcb-rotation.csv)); in its preview of 26 December every part with a pin 1 or a pole lay as on the board.
- Give the factory the `.d356` file of each job for the electrical comparison. The wanted test result is 10/10 (five Cores, five panels). The coordinates of the 47 marks in the table `pin-reference.csv` are seen from above and in the CPL's axes. When you look at the back, mirror the marks once only. For USB-C A1 is marked, in the other rows pad number 1; on C104K and on the speaker LS701 it is the plus end. Pin 1 is not the cathode on every diode. Compare above all the orientation of U7 and Q3 with the package drawing.
- The Core needs 5 ESP32-P4NRW32X for U1 (in stock on 26 December), 5 ESP32-C5-WROOM-1U-N16R8 for U2, 10 RT0402BRD0722K6L in total for R111/R113, 5 TNPW040231K2BEED for R119 and 5 RT0402BRD0710KL for R120; the Dock needs 5 TPS259474ARPWR for U11 and 5 TPS3700DSET for the contact board's U3. The [catalogue record](sourcing.csv) shows all of them in stock on 26 December. R709 takes 5 TNPW04023K92BEED. The quantities do not include losses and feeder leader. The maker's revision, the reel label and alternatives have to be approved in advance.
- The [parts fitted by hand](manual.csv) for five sets are 5 sockets (KH-2.54FH-2X12P-H5.0), 5 headers (PZ254V-12-24P), 10 PH headers, 5 RJ45, 5 ready-made cables and small parts. For the order of the cable follow the [first power-up plan](../../docs/rev-e-bringup.md).

## 2. To decide before fabrication

- [ ] The factory has approved the stack-up, the impedance coupon, filling and copper capping, 0.20 mm pads, 0201, the panel drawing and the separation from the carrier. The six short P4 power exits and the [11.32 mm path for V8](layout.txt) have been reviewed separately. The project target of 10 mm is exceeded.
- [ ] The assembly preview and the orientation have been checked. R314, R315 and R508 on the Core are empty. The stencil has 842 openings on the front. On the Dock panel only the top side is selected. The real sourcing plan is confirmed.
- [ ] If the factory can separate the first board, AOI, X-ray and, if possible, a functional test were done before the other four. If this option does not exist, it is accepted that all five boards may share the same design or assembly fault.

## 3. A separate record for every set at delivery

No physical test has been completed yet. Record the measurement file and the result in every column. If anything is abnormal, find its cause before you do the same step on the other boards.

| Check | 01 | 02 | 03 | 04 | 05 |
|---|---|---|---|---|---|
| Serial number, electrical test of the PCB, markings of U1/U2 and AOI | | | | | |
| Without power: polarity, short circuits, J3–J1, wrong orientation | | | | | |
| First start with a current limit, order of U17's and the P4's supplies | | | | | |
| Programming of P4 and C5, SDIO, Wi-Fi, reset | | | | | |
| USB in both orientations, unplugging the cable while in the Dock, and reverse current | | | | | |
| Full load on a 9 V PD charger, staying off on a 5 V source, start of 9V_SW, peaks of VBUS_9V/5V_DOCK/5V_LED | | | | | |
| Force to plug 24 pins, lock screw, USB-C lock, plugs | | | | | |
| Light line: pin order of the contact board's J2, 5 V, data, short circuit with the fault line, current limit, sensor open and shorted, temperature after 2 hours | | | | | |
| Speaker: soldering, sound level and current, air chamber | | | | | |
| Ethernet, RMII, display, VDD_FLASH and thermal load | | | | | |

## 4. Verification of the Gerbers

[Raw result of the check](cam-5.txt) • [Code](../../tools/reve_cam.py) • [Hashes of schematics and boards](boards.sha256)

The connections were rebuilt from the real Gerber polygons. The holes were taken out of the copper. Copper layers were joined electrically only where they touch the rim of a plated hole. The resulting groups of connections were compared with KiCad's IPC-D-356A coordinates and the schematic's pins. In the test one open circuit and one short circuit were applied to copies of the IPC files only.

This check judges the nominal geometry of the drawing. The real plating, the fabrication tolerances, the assembly machine's definitions of orientation and the product's behaviour under load need verification by the factory and on the prototype. The overlap of the paste is not a measurement of solder volume or print quality. The [order of measurements and the limits](../../docs/rev-e-bringup.md) apply.

After the full kit has been made with KiCad 10, run the optional independent check. The files are written into the local folder `out/fab`.

```sh
uv run --no-project --with gerbonara==1.6.3 --with shapely==2.2.0 python tools/reve_cam.py
```

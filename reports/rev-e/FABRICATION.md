# Maratus • Release E5 • Prototype RFQ and CAM instructions

PCB revisions: **core E5, dock-base E5, dock-contact E5**. The Gerber files carry these marks. Do not mix them with files of an earlier release.

Please quote **five finished single boards per job**. These are three separate jobs, five complete sets in total. Confirm the finished quantity and any supplier minimum before panel setup. Each Gerber ZIP describes one board. Return the panel drawing, stack-up, solder mask and stencil previews, impedance proposal and placement preview for approval before fabrication. No part substitutions or changes to the finished outline, pad geometry or controlled traces without review.

| Job | Finished profile envelope (mm) | FR-4 | Assembly per board |
|---|---|---|---|
| core | 74.0 × 73.2 | 8 layers, 1.2 mm, JLC08121H-3313 | Standard PCBA, top only, 232 placements |
| dock-base | 46.2 × 53.7, L-shaped | 4 layers, 1.6 mm, JLC04161H-3313 | Standard PCBA, both sides, 24 top and 14 bottom |
| dock-contact | 42.0 × 23.6, stepped | 2 layers, 1.6 mm | Standard PCBA, bottom only, 8 placements |

- Route on the centre of Edge.Cuts. The 0.10 mm profile line adds 0.10 mm to KiCad job bounding boxes. Keep all cutouts, among them the four 1.6 × 2.4 mm non-plated slots of the core at the bottom left, under LS701. Use separate PTH and NPTH files. Confirm finished dimensions and the four Ø2.20 mm NPTH holes on dock-contact. Use ENIG for this quote. KiCad's unspecified finish field is not a request for bare copper. Electrical net testing on all boards.
- For core and dock-base, specify **epoxy-filled, planarized and copper-capped vias in pad**. Check all pad overlaps, including off-centre ones. Confirm mask dams, 0.20 mm wide lands, 0.35 mm IC pitch, 0201 assembly, stencil release, thin traces and clearance. Report any proposed changes.
- For all three PCBA jobs please add breakaway process rails at least 5 mm wide, tooling holes and fiducials. Use fiducials on both assembled faces of dock-base. Use enlarged breakaway rails or a supplier working panel to meet the 70 × 70 mm Standard PCBA handling minimum for dock-base and dock-contact. Confirm the carrier design without changing the finished order quantity. Confirm connector clearance, tab placement, routing and depanelization. Keep rails and tabs clear of connector overhangs, cutouts, copper and the USB-C mouth at the board edge. Supply separated boards. BOM and placement files are per single PCB in mm, with Y positive up. Replicate placements with the panel. Confirm pin 1, rotation, polarity and bottom orientation.

## Electrical test and first article

- Please compare the CAM netlist with the matching IPC-D-356A .d356 file in each job folder. Use the board outline and drill coordinates to register the files. Report any discrepancies and test all 15 bare PCBs for opens and shorts before assembly. Return the test results with the board lot IDs. Keep the test files separate from the Gerber layers.
- core: the USB-C receptacle J1 overhangs the bottom board edge by 0.79 mm. Keep process rails, tabs and fixtures clear of it: x 31 to 43 mm from the left edge, seen from the top.
- The five-set manufacturing archive includes pin-reference.csv for inspection. X and Y use the unmirrored top-view coordinates of the single-board CPL, in mm. Check PCB pad 1 (A1 for USB-C), pin markings, diode polarity and bottom-side mirroring against your actual library. Use the matching BOM and CPL for placement.
- Please confirm whether you can provide first-article photos, AOI and X-ray of hidden joints including the exposed P4 pad and power ICs before placing the remaining boards. Quote any additional fee or minimum first. No powered testing without the agreed fixture, loads and procedure.

## Impedance control for core and dock-base

Target ±10% with coupon and TDR report. Match the actual copper, mask and dielectric build. Reference outer finished copper 35 µm, inner copper 15.2 µm, outer dielectric 99.4 µm. The Gerber jobs include layer order and thickness. Check the actual routing including local escapes before proposing edits.

| Board and signals | Target | Signal layer • reference | Representative width / edge gap in mm |
|---|---|---|---|
| Core USB | 90 Ω differential | Outer • adjacent ground | 0.1356 / 0.1502 |
| Core DSI and Ethernet MDI | 100 Ω differential | Outer • adjacent ground | 0.1041 / 0.1501 |
| Core DSI and Ethernet MDI | 100 Ω differential | L3 • L2 and L4 | 0.100 / 0.208 |
| Core SDIO | 50 Ω single | Outer • adjacent ground or L3 • L2 and L4 | 0.1509 outer, 0.108 inner |
| Core RMII | 50 Ω single | Outer • adjacent ground | 0.152 |
| Dock-base Ethernet MDI | 100 Ω differential | Outer • local ground | 0.136 / 0.164 |

## Assembly

- Core R709 must be **TNPW04023K92BEED** (C4000048), 3.92 kΩ, 0.1%, 25 ppm/K, 0402. Check ESP32-P4NRW32X silicon revision and C5 module variant before procurement.
- Use the single top paste layer supplied inside the E5 core ZIP. It has 863 openings. Keep R314, R315 and R508 unpopulated and free of paste. Exclude core bottom from stencil and automated assembly. SW701, D703 and the 2 x 12 socket P1 are for hand assembly.
- Core LS701 is a surface-mount speaker, FUET FS-1340 (C482342). Its data sheet gives no reflow profile. Please confirm in writing that you reflow this part, and at which peak temperature. If not, quote Same Sky CMS-131304-SMT-TR on the same lands (260 °C peak, bake and use within 4 weeks as its data sheet says). No board wash after LS701 is fitted: its sound opening is open.
- Include U7, Q3 and R103 on the back of dock-base. Exclude J2 and J3 from automated placement. Both will be hand fitted.
- Use only the matching per-board BOM and CPL. Do not order from the combined reference table. Obtain approval for unavailable parts and all exceptions before starting.

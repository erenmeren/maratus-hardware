# Maratus • Release E11 • Prototype RFQ and CAM instructions

PCB revisions: **core E5, dock-base E11, dock-contact E11**. The Gerber files carry these marks. Do not mix them with files of an earlier release.

Please quote **two jobs: five single core boards and five dock-panel panels**, five complete sets in total. dock-panel is our own finished panel (panel by customer, two designs): the two boards of the Dock with rails, fiducials, tooling holes and mouse-bite tabs. Do not add rails and do not separate it: deliver the assembled panels whole. Confirm the finished quantity and any supplier minimum. Return the panel drawing, stack-up, solder mask and stencil previews, impedance proposal and placement preview for approval before fabrication. No part substitutions or changes to the finished outline, pad geometry or controlled traces without review.

| Job | Finished profile envelope (mm) | FR-4 | Assembly per board |
|---|---|---|---|
| core | 74.0 × 73.2 | 8 layers, 1.2 mm, JLC08121H-3313 | Standard PCBA, top only, 232 placements |
| dock-panel | 82.6 × 71.7 panel; in it dock-base 46.2 × 53.7, L-shaped, and dock-contact 42.0 × 34.4, stepped | 4 layers, 1.6 mm, JLC04161H-3313 | Standard PCBA, top only, 67 placements |

- Route on the centre of Edge.Cuts. The 0.10 mm profile line adds 0.10 mm to KiCad job bounding boxes. Keep all cutouts, among them the four 1.6 × 2.4 mm non-plated slots of the core at the bottom left, under LS701. Use separate PTH and NPTH files. dock-panel: 2 mm routed slots, eight tabs 4.6 mm wide with five 0.6 mm NPTH holes each at 1.0 mm pitch on the board edges (nine rows of holes: one tab has a row on both sides), no hole inside a courtyard, four 2.0 mm tooling holes, three 1.0 mm fiducials. Its dock-contact part has four Ø2.20 mm NPTH holes and no copper on the inner layers but one ground land each: this is intended, please add no copper thieving inside the two boards. Use ENIG for this quote. KiCad's unspecified finish field is not a request for bare copper. Electrical net testing on all boards.
- For core specify **epoxy-filled, planarized and copper-capped vias in pad**. dock-panel needs no filled vias: none of its holes lies in a solder land, tenting with solder mask on both sides is enough. For core check all pad overlaps, including off-centre ones. Confirm mask dams, 0.20 mm wide lands, 0.35 mm IC pitch, 0201 assembly, stencil release, thin traces and clearance. Report any proposed changes.
- For core please add breakaway process rails at least 5 mm wide, tooling holes and fiducials. Confirm connector clearance, tab placement, routing and depanelization. Keep rails and tabs clear of connector overhangs, cutouts, copper and the USB-C mouth at the board edge. Supply separated core boards. The core's BOM and placement files are per single PCB, those of dock-panel per panel, in mm, with Y positive up. Confirm pin 1, rotation and polarity.

## Electrical test and first article

- Please compare the CAM netlist with the matching IPC-D-356A .d356 file in each job folder. Use the board outline and drill coordinates to register the files. Report any discrepancies and test all 5 bare core boards and all 5 bare panels for opens and shorts before assembly. Return the test results with the board lot IDs. Keep the test files separate from the Gerber layers.
- core: the USB-C receptacle J1 overhangs the bottom board edge by 0.79 mm. Keep process rails, tabs and fixtures clear of it: x 31 to 43 mm from the left edge, seen from the top.
- The five-set manufacturing archive includes pin-reference.csv for inspection. X and Y use the unmirrored top-view coordinates of the job's CPL, in mm. Its centre and offset columns belong to the `-cpl.csv` files, its pin positions to the board and so to both. Check PCB pad 1 (A1 for USB-C), pin markings, and diode polarity against your actual library. Use the matching BOM and CPL for placement.
- Each job folder has two placement files. **JLCPCB: use `maratus-core-cpl-jlcpcb.csv` and `maratus-dock-panel-cpl-jlcpcb.csv`.** They carry the angles and centres of JLCPCB's own part library. Any other factory: use the files ending in `-cpl.csv`, with KiCad's angles (IPC, counter-clockwise, 0 as the footprint is drawn). Either way the part has to lie as pin-reference.csv, the silkscreen and the data sheet say. The speaker LS701 has its plus at the top right, seen from the top with the USB-C at the bottom: turned by 180 degrees it is not connected.
- Please confirm whether you can provide first-article photos, AOI and X-ray of hidden joints including the exposed P4 pad and power ICs before placing the remaining boards. Quote any additional fee or minimum first. No powered testing without the agreed fixture, loads and procedure.

## Impedance control for core and dock-panel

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
- Use the single top paste layer supplied inside the core ZIP. It has 842 openings. Keep R314, R315 and R508 unpopulated and free of paste. The ZIP holds no bottom paste layer: exclude core bottom from stencil and automated assembly. SW701, D703 and the 2 x 12 socket P1 are for hand assembly.
- Core LS701 is a surface-mount speaker, FUET FS-1340 (C482342). Its data sheet gives no reflow profile. Please confirm in writing that you reflow this part, and at which peak temperature. If not, quote Same Sky CMS-131304-SMT-TR on the same lands (260 °C peak, bake and use within 4 weeks as its data sheet says). No board wash after LS701 is fitted: its sound opening is open.
- dock-panel: all 67 automated placements are on the top side. References of the dock-contact part end in K. U9 and U10 are TPS62933DRL in SOT-583 (0.5 mm pitch), U11 is TPS259474ARPWR in a 2 x 2 mm VQFN-HR (0.5 mm pitch, L-shaped corner lands and two long lands in the middle, land pattern and stencil as in TI's drawing RPW0010A), U3K is TPS3700DSET in a 1.5 x 1.5 mm WSON-6 beside the board's edge: check pin 1 of all of them. D1 is bidirectional. C104K is a polarized polymer capacitor, 2.8 mm high: check its positive end. Leave J2, J3, J1K and P1K empty: they are hand fitted after separation.
- Use only the matching BOM and CPL of each job (which CPL: see above). Do not order from the combined reference table. Obtain approval for unavailable parts and all exceptions before starting.

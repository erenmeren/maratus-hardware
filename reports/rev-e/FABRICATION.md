# Maratus • PCB revision E • Assembly E1 • Prototype RFQ and CAM instructions

Please quote three separate jobs. Each Gerber ZIP describes one board. Return the panel drawing, stack-up, solder mask and stencil previews, impedance proposal and placement preview for approval before fabrication. No part substitutions or changes to the finished outline, pad geometry or controlled traces without review.

| Job | Finished profile envelope (mm) | FR-4 | Assembly per board |
|---|---|---|---|
| core | 74.0 × 76.9 | 8 layers, 1.2 mm, JLC08121H-3313 | Standard PCBA, top only, 227 placements |
| dock-base | 46.2 × 25.0 | 4 layers, 1.6 mm, JLC04161H-3313 | Standard PCBA, both sides, 32 top and 16 bottom |
| dock-contact | 38.0 × 9.0 | 2 layers, 1.2 mm | Bare PCB only, no stencil |

- Route on the centre of Edge.Cuts. The 0.10 mm profile line adds 0.10 mm to KiCad job bounding boxes. Keep all cutouts and tabs. Use separate PTH and NPTH files. Confirm finished dimensions and the two asymmetric Ø2.20 mm NPTH holes on dock-contact. Use ENIG for this quote. KiCad's unspecified finish field is not a request for bare copper. Electrical net testing on all boards.
- For core and dock-base, specify **epoxy-filled, planarized and copper-capped vias in pad**. Check all pad overlaps, including off-centre ones. Confirm mask dams, 0.20 mm wide lands, 0.35 mm IC pitch, 0201 assembly, stencil release, thin traces and clearance. Report any proposed changes.
- For both PCBA jobs please add breakaway process rails at least 5 mm wide, tooling holes and fiducials. Use fiducials on both assembled faces of dock-base. Panelize dock-base to meet the 70 × 70 mm minimum, e.g. a 2 × 3 array before rails. Confirm connector clearance, tab placement, routing and depanelization. Keep rails and tabs clear of connector overhangs, cutouts, copper and antenna/board extensions. Supply separated boards. BOM and placement files are per single PCB in mm, with Y positive up. Replicate placements with the panel. Confirm pin 1, rotation, polarity and bottom orientation.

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

## Assembly E1

- Core R709 must be **TNPW04023K92BEED** (C4000048), 3.92 kΩ, 0.1%, 25 ppm/K, 0402. Check ESP32-P4NRW32X silicon revision and C5 module variant before procurement.
- Use the single top paste layer supplied inside the E1 core ZIP. It has 799 openings. Keep R314, R315 and R508 unpopulated and free of paste. Exclude core bottom from stencil and automated assembly. SW701, D703 and the 20 individual P1 targets are for hand assembly.
- Include U7, Q3, D3 and R103 on the back of dock-base. Exclude J2 and J3 from automated placement. Both will be hand fitted.
- Use only the matching per-board BOM and CPL. Do not order from the combined reference table. Obtain approval for unavailable parts and all exceptions before starting.

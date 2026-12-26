<!-- boardrepo-badge:v1 -->
[![View on BoardRepo](https://boardrepo.com/badge/github.svg?v=2)](https://boardrepo.com/b/7a2e2b86-81b3-472d-b95d-0ad83665ae97?ref=github-readme)
<!-- /boardrepo-badge:v1 -->

# Maratus hardware · Rev E

**A candidate for a prototype. Series production has to wait.** [Rev E review](reports/rev-e/README.md) • [Design specification](docs/design-spec.md) • [Layout rules](docs/layout-brief.md) • [Assembly list](reports/rev-e/assembly.csv)

An ESP32-P4NRW32X drives a 480 × 480 Startek panel over two lanes. The ESP32-C5-WROOM-1U-N16R8 is connected over four-bit SDIO and needs an external antenna. The IP101GRI is on the Core. 10/100 Ethernet reaches the RJ45 with magnetics on the Dock base board through the rear socket and a ten-wire cable. Without the Dock the same socket is open to developers: [pin list](docs/rear-socket.md).

The [simulator](simulator/README.md) shows the device, the two ways of the Wi-Fi set-up, the states of supply and faults, and the heat on one page. Open `simulator/site/index.html` in a browser. All values are calculated, none is measured.

| KiCad 10 | Board | Function |
|---|---|---|
| [Core](hardware/core/maratus-core.kicad_pro) | 8 layers · 1.2 mm | Processor, Wi-Fi, display, PHY, USB-C for service and supply, choice between two sources, speaker |
| [Dock base board](hardware/dock-base/maratus-dock-base.kicad_pro) | 4 layers · 1.6 mm | USB-C 9 V input with an input switch, two separate 5.1 V converters for the Core and the LEDs, RJ45 and J3 |
| [Contact board](hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 layers · 1.6 mm | 24-pin header, identity resistor, cable header, the light line's driver, temperature sensor and heat cut-off |

**Connection of the Dock:** Ethernet carries data, USB-C carries power. The board has no PoE circuit to take power. A single long PoE line needs a compatible, isolated active splitter and two short outputs. Do not connect passive PoE. The Dock needs a USB-C PD charger that gives 9 V, with at least 2 A at 9 V (18 W and more). On a 5 V charger without 9 V, on a computer's port and on an A–C cable it stays off, and an input switch keeps out a voltage that is too high. It connects the Dock about a second after the plug, when the charger is ready. After an overload it switches on again by itself; the plug stays in. The loss in the cable does not reach the Core, because the 5.1 V are made inside the Dock. The Core and the light line have a converter each, so screen, sound and light do not dim one another. The USB-C socket is under the cover, a locking part holds its plug, and the cable cannot be pulled out from outside. Ethernet is optional; its opening is in the rear wall and has a plug. The Dock gives no USB-C data port.

## Assembly

The Dock's pins go into the 24-way socket on the Core's back, and an M4 screw locks it from inside. [Shell](mechanical/dock/maratus-rev-e-shell.stl), [base plate](mechanical/dock/maratus-rev-e-plate.stl), [USB-C lock](mechanical/dock/maratus-rev-e-usb-lock.stl), [LAN filler](mechanical/dock/maratus-rev-e-filler-lan.stl) and [LAN plug](mechanical/dock/maratus-rev-e-lan-plug.stl) have to come from the same set. The base plate has no screws: two hooks in front and two spring arms at the sides hold it. With the plate off, the cable and the Core's key can be reached; the lock does not open. First do the [check of orientation and continuity](docs/rev-e-bringup.md) without power.

- The Dock base board is assembled by machine on the front only, with 45 placements. J2 and J3 are fitted by hand. On the contact board P1 and J1 are soldered by hand. For the order both Dock boards are on one panel: `python3 tools/dock_panel.py` writes the panel with its tabs into `out/fab/dock-panel` and compares it with the two boards.
- The programmable light line is on the Dock's upper rim and closes the gap between Core and Dock. The Core alone has no light. A 1 W speaker and an I2S amplifier are there for speech and melodies. [Light line](docs/design-spec.md#light-line) · [Speaker](docs/design-spec.md#speaker)
- On the Core TP501 is the PHY_3V3 output of U17. TP502, 2.20 mm beside it, is ground. R708 is 31.6 kΩ and R709 3.92 kΩ, both 0.1 % and 25 ppm/K. Use Vishay TNPW04023K92BEED / C4000048 for R709.
- For the [prototype's fabrication kit](reports/rev-e/CAM.md) run `python3 tools/reve_package.py` after the verification and the mechanical outputs. `out/fab/maratus-rev-e10.zip` holds three separate sets of Gerbers, assembly files, schematic PDF, STEP and print files. The Core's Gerber contains the top stencil without the openings of the three parts that stay empty. For an order use only the board archives under `out/fab/rev-e10/`.
- [Tests](reports/rev-e/README.md) · [Check of the fabrication output](reports/rev-e/revision.txt) · [Test of wrong orientation](reports/rev-e/keying.txt) · [Difference from E5](reports/rev-e/delta.txt)

## First order of five sets

[Fabrication and acceptance check](reports/rev-e/pilot-5.md) • [Connectivity of the Gerbers](reports/rev-e/cam-5.txt) • [Instructions for the factory](reports/rev-e/FABRICATION.md)

`tools/reve_cam.py` makes new IPC-D-356A files from the order kit. If the checks pass, it writes `out/fab/maratus-rev-e10-5sets.zip`, which holds only the files the factory needs for the Core and the Dock's panel, the lists for the electrical test and the pin orientations. Beside each placement file lies one for JLCPCB (`…-cpl-jlcpcb.csv`) with the angles and centres of its part library, from [this table](hardware/inputs/jlcpcb-rotation.csv); any other factory gets the normal file. Upload the Gerber archives one by one. Ask for five finished pieces of each board.

## To decide before the order

[Review and raw results](reports/rev-e/README.md) • [First power-up and acceptance plan](docs/rev-e-bringup.md) • [Sourcing record](reports/rev-e/sourcing.csv)

| Subject | What is left |
|---|---|
| Supply and reset | U17 feeds the Ethernet PHY and the P4's IO4/6. Watch the main 3V3 and PHY_3V3 separately, each at its load. The 2.93 V supervisor does not guarantee that the ESP's lower limit of 3.0 V is kept. |
| Dock supply | In the calculation full light, full sound and the light line together stay below the limits, with 5V_SYS at 4.36 V or more. The input switch opens at 7.2 V and cuts above 11 V and at 2.8 A. Its start, and the start-up, heat and load steps of the two converters and different PD chargers are to be measured. The examples for [power](hardware/firmware-reference/revd_dock.h) and [heat](hardware/firmware-reference/revd_thermal.h) have to go into the application. |
| Light line | Total average current 1 A: one colour and the rainbow at full brightness, white fixed at about half because of its heat. It makes 5 W of heat; the shell has to be printed in ASA, PLA softens. In a very hot room the light goes off and the screen dims, and [both come back by themselves](docs/design-spec.md#temperature-and-power-management). The sensor on the contact board cuts the light at 78–84 °C, and when the sensor breaks, without software. A short in the strip is reported to the Core. These are calculations. Pulsed current, temperature, the even light of the ring and the strip's effect on Wi-Fi are to be measured. |
| Speaker | When the Core runs from a weak source on its own USB-C, the firmware has to limit the sound to −6 dB. Reflow soldering, the tightness of the air chamber, the quality of the sound and the effect of the magnets are to be tried. |
| Dock mechanics | The force to plug 24 pins, the fit of the LAN plug, the length of the USB-C plug and the plate's spring arms are not measured. No part has been printed. |
| Signals and layout | The short narrow sections at six power exits of the P4, RMII's high level, the high-frequency impedance of HP and the fabrication stack-up are to be examined. |
| Panel and body | The match J2.1 → panel 20 agrees in the drawings. Under the wide FPC there are 0.37 mm nominal. Check it with a real panel. |
| Fabrication | 233 via centres on the Core and 4 on the base board lie in SMD pads. The factory has to approve filling, capping, 0.20 mm pads, 0201, solder mask and the assembly of the back. |
| Sourcing | The [catalogue record](reports/rev-e/sourcing.csv) shows stock for five sets of every part on 26 December 2026; it changes daily. Read it again, and confirm the modules' revision and the quantity. |

### Layout and the exception that is left

In the [layout check](reports/rev-e/layout.txt) 191 checks passed. One project exception stays open. There are no errors and no warnings, and 76 lines of information. No waiver for this connection is defined in the KiCad DRC. The factory has to review [six short supply exits](docs/layout-brief.md).

| Rule | Place | Result |
|---|---|---|
| V5 | U1.75 VDD_LDO | **Closed.** Copper from pad to pad is 0.55 / 2.47 / 2.89 mm for C247, C226 and C248. All three are connected directly on F.Cu |
| V8 | U1.71 → 30 VDD_FLASH | **Open.** The straight distance between the centres is 10.65 mm. The project target of 10 mm stays. The new path is 11.32 mm. B.Cu and In2.Cu run in parallel between two shared vias. [DC model](reports/rev-e/flash.txt) and [prototype plan](docs/rev-e-bringup.md) |

## Rebuilding

It needs KiCad 10, its standard libraries, and pcbnew and NumPy in the system's Python. The analysis uses a C11 compiler, ngspice, SciPy, build123d and openEMS/CSXCAD. Prepare the environment of the [field solver](tools/check_em.py) separately. Without `SCIENCE_PYTHON` the tools look for SciPy and CAD first in `out/tools/cadenv/bin/python`, then in `python3`. The field solution uses `out/tools/openems/venv/bin/python`, the converter's plots use a `PLOT_PYTHON` with Matplotlib or `out/tools/emenv/bin/python`. The copper and heat scripts need SciPy and Pillow in `out/tools/cadenv/bin/python`. Model and material files may need the internet on the first run.

```sh
git submodule update --init --recursive
tools/check_all.sh digital
tools/test_revd_rebuild.sh
tools/check_all.sh all
```

The first check covers ERC, DRC, schematic against PCB, pins, cable, assembly, fabrication geometry and layout. The [clean build test](reports/rev-e/rebuild.txt) builds the schematics, the boards and the local library in a new folder from the sources in Git and compares the files. The full run adds copper, heat, PDN, transients, converters, impedance, fields, the example firmware and the mechanics. Depending on the machine it can take several hours. The reports are in `reports/rev-e`, the fabrication previews in `out/fab/rev-e`. A command that ends with zero does not close the open risks. Also follow the [file of manual assembly](reports/rev-e/manual.csv). The [measurement commands](docs/rev-e-bringup.md) for voltages, start-up order and timing run separately.

### Changing the sources

Change the schematic through `tools/sheets`, the pin maps and `tools/maratus_lib.py`. The [layout sources](tools/layout) hold the board outlines, zones, positions and explicitly described tracks. Changes made by hand in a `.kicad_pcb` alone are lost at the next build. A new connection needs its track drawn. The following order rewrites the schematics, then the three PCBs.

```sh
python3 tools/dock_sch.py
python3 tools/sch.py gen
python3 tools/pcb.py finish
python3 tools/dock_pcb.py finish
tools/check_all.sh digital
```

`place` writes a placement preview without copper into `out/pcb`. `route` and `finish` rebuild the recorded tracks, and run DRC and the comparison with the schematic before they replace the board. `fab` also calls the check of the three boards and the export of the previews. Once the assembly list exists, `tools/revd_step.sh` renews the STEP files, the six printed parts, the test of wrong orientation and the mechanical report. When the design changes, compare the [expected pin functions](hardware/inputs/rev-d-pin-functions.csv) with the makers' documents again.

`reports/rev-b`, `reports/rev-c` and `reports/rev-d` belong to earlier versions. The application repositories are erenmeren/maratus-firmware and erenmeren/maratus-admin. This repository holds independent C examples for power and temperature management. The application firmware is in a separate repository.

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 the Maratus authors.

Manufacturer documents in docs/reference belong to their respective publishers. The [Espressif KiCad library](hardware/lib/espressif/LICENSE.md) has its own licence, and so have the simulator's [libraries and fonts](simulator/lib/LICENSES.md). The local ESP32-P4X symbol adapts Espressif's symbol by declaring VDD_ANA and VDD_BAT as power inputs. The local 7499010121A footprint adapts the KiCad project's Connector_RJ footprint with edge silkscreen changes. The USB4105_GF_A_R024 footprint adapts KiCad Connector_USB USB4105-GF-A with rounded ground pads adjacent to the locating holes. The adapted library material retains [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/).

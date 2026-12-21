<!-- boardrepo-badge:v1 -->
[![View on BoardRepo](https://boardrepo.com/badge/github.svg?v=2)](https://boardrepo.com/b/7a2e2b86-81b3-472d-b95d-0ad83665ae97?ref=github-readme)
<!-- /boardrepo-badge:v1 -->

# Maratus hardware • Rev B

The ESP32-P4NRW32X Core drives a Startek KD040WXFID017 480 × 480 display. An ESP32-C5-WROOM-1U-N8R8 module provides wireless connectivity via SDIO and needs an external antenna. The IP101GRI PHY is on the Core. Its Ethernet pairs cross the removable Dock contacts and an eight-wire harness.

**Prototype review only.** Read the [engineering report and commissioning procedure](reports/rev-b/README.md) before ordering. There is no lab validation. No firmware is included. For the Dock use a 5 V USB-C source advertising 3 A and a separate Ethernet cable. The RJ45 carries data only. For one long PoE cable the external splitter needs separate RJ45 data and compatible 5 V USB-C outputs. Never feed raw PoE voltage into either board.

| KiCad 10 project | Board | Role |
| --- | --- | --- |
| [Core](hardware/core/maratus-core.kicad_pro) | 8 layers, 1.2 mm | Compute, display, radio, PHY, USB-C service and power, power selection |
| [Dock base](hardware/dock-base/maratus-dock-base.kicad_pro) | 4 layers, 1.6 mm | USB-C current detection and protected paths, Ethernet magnetics, J3 harness |
| [Dock contacts](hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 layers, 1.2 mm | 14 springs, 6 vacant positions, ID resistor and eight solder lands |

The saved KiCad PCBs are the layout sources. Edit these in KiCad. The old layout generators in tools/pcb.py and tools/dock_pcb.py are disabled for Rev B. The legacy six-layer layout brief and historical checks are background material. Older reports and proposed parts lists are archived under archive-5c089de. Use the [assembly table](reports/rev-b/assembly.csv) and [expected pin functions](hardware/inputs/rev-b-pin-functions.csv) for this branch.

## Reproduce the review

Initialize the Espressif library submodule. Install KiCad 10 with standard libraries, the Python pcbnew module, ngspice, NumPy and SciPy. Mechanical checks also need build123d and the 3D model libraries. SCIENCE_PYTHON selects the interpreter for SciPy and build123d. With no override, the scripts look for out/tools/cadenv/bin/python and then python3.

~~~sh
git submodule update --init --recursive
tools/check_all.sh
tools/revb_step.sh
~~~

The first command after initialization runs connectivity, pin, footprint, DFM and model checks. It writes review data under reports/rev-b and preview fabrication files under out/fab/rev-b. The second refreshes PCB STEP files and checks nominal fits. Review individual STEP export warnings and the approximate solid envelopes. Use tools/dock_print.py with build123d to refresh the printable Dock. The enclosure assembly uses a PCB placeholder. Use the separate PCB STEP files for the components.

To change schematics, edit tools/sheets, the GPIO maps or tools/maratus_lib.py. Run python3 tools/dock_sch.py followed by python3 tools/sch.py gen. Both overwrite schematic sources. Review the PCB updates in KiCad and rerun the checks. KiCad rewrites UUIDs on regeneration.

Related repositories include erenmeren/maratus-firmware and erenmeren/maratus-admin.

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 the Maratus authors.

Manufacturer documents in docs/reference belong to their respective publishers. The [Espressif KiCad library](hardware/lib/espressif/LICENSE.md) has its own licence. The local ESP32-P4X symbol adapts Espressif's symbol by declaring VDD_ANA and VDD_BAT as power inputs. The local 7499010121A footprint adapts the KiCad project's Connector_RJ footprint with edge silkscreen changes. The adapted library material retains [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/).

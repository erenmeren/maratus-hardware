# Maratus Rev E · Review of Core and Dock

**27 December 2026 · Core E5, Dock base board and contact board E11 · A candidate for a prototype. Approval for series production is pending.** Nothing has been fabricated, printed or measured. The results here are calculations and checks of the drawings. The three boards have 8 / 4 / 2 copper layers.

[Specification](../../docs/design-spec.md) · [Layout](../../docs/layout-brief.md) · [Rear socket](../../docs/rear-socket.md) · [Prototype plan](../../docs/rev-e-bringup.md) · [Difference from E5](delta.txt) · [PCB hashes](boards.sha256) · [Hashes of the mechanical files](mechanical.sha256)

**Order files.** The [record of the archive's verification](release.txt) compares the files in the kit with a new export of these three boards. The [fabrication instructions](FABRICATION.md) and the [order notes](CAM.md) have to be used with the same set. Wait for the panel drawing and the factory's approval. The [print check](print.txt) covers 24 STL files. One zero-area triangle with two coinciding corners was removed from each of the seven trial copies of the key. The CAD solids have not changed.

The [acceptance table for five sets](pilot-5.md) and the [Gerber connectivity check](cam-5.txt) are the last check before an order. The connections rebuilt from the Gerber copper matched the schematic and the IPC-D-356 list: Core 877, Dock base board 136, contact board 59, the two boards' [panel](../../tools/dock_panel.py) 198 SMD test points; no open or short circuit.

## 1. Connection and supply of the Dock

- **Socket.** The Core's P1 matches the 24 pins on the Dock's contact board one to one. In the [test with solid models](keying.txt) the overlap is 0.000 mm³ in the right orientation and 19.0 mm³ when turned by 180°. The Core does not sit the wrong way round. If the contact board is turned over, the screw holes miss by up to 7.57 mm. The base board is L-shaped and fits one way only. The cable has polarized housings at both ends. That it is 1–1 from end to end still has to be measured.
- **Source.** The Dock starts on a USB-C PD charger that gives at least 2 A at 9 V. U8 [HUSB238](../../docs/reference/husb238.pdf) asks for it, two [TPS62933](../../docs/reference/tps62933.pdf) make 5.1 V: U9 for the Core, U10 for the LEDs only. A source that stays at 5 V never starts the Dock.
- **Input switch.** U11 [TPS259474A](../../docs/reference/tps25947.pdf) stands between the USB-C socket and everything else. It [opens](power.txt) at 7.34 V (7.06–7.65 V), closes below 6.66 V, cuts above 11.11 V (10.71–11.58 V) and at 2.78 A (2.44–3.05 A) after about 2 ms, and then tries again by itself about every 110 ms until the fault is gone; the plug stays in. C134 makes it open 0.29 s at the earliest after a charger begins to go from 5 V to 9 V, typically 0.7 s: a USB PD charger has up to 285 ms for that and allows 500 mA until then. If the charger goes back to 5 V for less than about 0.7 s (0.2 to 1.3 s with tolerances) and then to 9 V again, C134 is still charged and the converters start while the voltage rises: this has to be tried on real chargers. After a USB PD hard reset (0 V for at least 0.66 s) the full delay applies again. It raises the voltage behind it within about 10 ms: at the plug hang 2.0 µF before the contract, USB Type-C allows 10 µF. If R120 is open and U8 asks for 20 V, U11 does not open by the calculation. The two converters start at 7.35 V at most and stop at 5.69 V at least, so they start with U11 and stop before it. At 2 A it loses 0.18 W.
- **Current.** In [90 static scenarios](dock-paths.txt) full backlight, full sound and the 1 A light line together stay below the limits, even with one of the wires broken. The smallest margins: single wire and Core input 325 mA, the Core's converter 1.3 A, a 2 A charger 106 mA, U11's lowest limit 384 mA. If the LED switch runs at its highest limit (1.21 A) in a fault, the charger's current exceeds 2 A by 58 mA. The lowest 5V_SYS is 4.36 V. Efficiency 90 % of the Dock's converters, charger 8.55 V and cable 0.25 Ω are assumed; at 85.6 % efficiency the 2 A are used up. The control loop has not been simulated; start-up and load steps have been, for the [simulator](../../simulator/README.md) only. The [heat estimate](power.txt) for U9 at 1.7 A is 0.96 W and a rise of 58 °C.
- **Mechanics.** There is no overlap between [all parts of the Dock](mechanical.txt). The size is 86.6 × 129.8 × 63.2 mm, the allowance for the cable included. In the [print files](mesh.txt) every edge closes with a reversed mate. The base board hangs on the shell with four M2 screws, there is no tray. The base plate has no screws: two hooks in front, two spring arms at the sides. The calculated strain in the arms is about 0.5 %, the material is PETG. A locking part supports the USB-C plug against the rear wall; it comes in eight lengths. With the plate off the key is reached through a 16 mm hole; the lock screw stays shut.
- **Plugging force.** While the Core is pressed onto the Dock, the board bends by 0.17 mm beside the socket for every 10 N. At about 9 N the USB-C shell rests on its seat in the body and holds the board. At 50 N the speaker's corner moves by 0.08 mm, with a gap of 0.37 mm. J1's solder joints carry the rest of the force. The socket's data sheet gives no plugging force. `python3 tools/board_bend.py`

## 2. VBUS detection of the service port

R708 is a [Yageo RT](../../docs/reference/yageo_rt_series.pdf) 31.6 kΩ, R709 a [Vishay TNPW04023K92BEED](../../docs/reference/vishay_tnpw_e3.pdf) 3.92 kΩ (C4000048). Both are 0402, 0.1 % and 25 ppm/K. By the [TPS3700 p. 6](../../docs/reference/tps3700.pdf#page=6) comparator B has limits of 396–404 mV rising and 387–400 mV falling. The [TS3USB31E](../../docs/reference/ts3usb31e.pdf) U14 connects the data path while OE is low.

The calculation is `VBUS = VIT × (1 + R708/R709) + IIN × R708`. The [tests](revision.txt) take the initial tolerance and the temperature drift of the two resistors independently. The input current of ±15 nA is specified at 0.1 V, so at the threshold it is an assumption for sensitivity. The drift over 100 K is a calculation of the limit.

| Condition | Data connects | Data disconnects |
|---|---|---|
| Initial tolerance and input current | 3.581–3.668 V | 3.500–3.631 V |
| In addition 100 K of temperature difference | 3.566–3.684 V | 3.484–3.648 V |

1. The [USB 2.0 Connect Timing ECN](https://www.usb.org/document-library/usb-20-specification) Table 7-7 sets the session threshold to 0.8–4.0 V. When rising, 316 mV are left to the upper limit. 3.01 kΩ and 3.40 kΩ miss this target.
2. By [USB Type-C 2.5](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-25) Table 4-3 and §4.5.2.2.5.2 the 5 V sink's disconnect range of 0.8–3.67 V was chosen as the project's target for the data switch too. The smallest margin is **22 mV**. U15's only task is to drive the data switch. The Type-C state transitions and the timing have to be measured separately.
3. When the Dock feeds the Core, the [P4's GPIO25](../../docs/reference/esp32-p4_datasheet_en.pdf) can give current to VBUS through D+ and [D701.5](../../docs/reference/usblc6-2.pdf). Even with a diode drop of zero assumed, the lower limit for disconnecting is 135 mV above U17's static upper limit of 3.3495 V. 4.99 kΩ does not give this margin. This calculation does not bound other leakage, ringing or the [TPS2121's](../../docs/reference/tps2121.pdf) transfers. The reverse current has to be measured separately for USB 2.0 §7.2.1.

An example with J1 alone and full backlight, assuming a 4.75 V source, a 0.25 Ω cable, an 85 mΩ mux and 85 % efficiency:

| Source advertises | Sound | Current | J1 | 5V_SYS |
|---|---|---|---|---|
| 1.5 A | −6 dB at most | 1.338 A | 4.415 V | 4.302 V |
| 3 A | full | 1.722 A | 4.319 V | 4.173 V |

The Core reads what the source advertises from the CC pins and limits the sound by it. The [prototype plan](../../docs/rev-e-bringup.md) covers the tests of connecting and unplugging the cable.

## 3. Shell, measurement and order

| Subject | Result |
|---|---|
| Dock R103 | [Yageo RV1206FR-071ML](../../docs/reference/yageo_rv_series.pdf), 1 MΩ 1 %, 0.25 W, 500 V at most. In parallel with C105 1 nF 2 kV. No claim of 2 kV strength or isolation. |
| [Würth RJ45](../../docs/reference/wurth_7499010121A.pdf) | A project rule of 0.50 mm for CHASSIS on four layers. At least 0.500 mm on four layers in KiCad's copper geometry. [Base board](checks.txt) TX 23.94 mm, RX 25.11 mm. The whole channel, cable included, needs a test on the prototype. |
| Pair lengths | On the Core and the contact board the socket's pins are at different distances from the two sides of a pair. The limit is 1 mm per board for Ethernet and 1.27 mm for USB. The largest differences are 0.90 mm (contact board TX) and 1.12 mm (the Core's accessory USB). The limits are the project's own. |
| U17 | On the front TP501 PHY_3V3 and TP502 GND are 2.20 mm apart. From U17.5 to TP501 it is 2.48 mm between centres. Measure U17's output and the loads at U7 and the P4 separately. |
| L401 | Schematic and BOM carry the same [Coilcraft LPS4018-472MRC](https://www.coilcraft.com/en-us/products/power/shielded-inductors/ferrite-drum/lps/lps4018/lps4018-472/) and the code C4153163. [Local data sheet](../../docs/reference/coilcraft_lps4018.pdf). |
| Assembly | The check of [BOM and CPL](handoff.txt) and of the [paste Gerber file](revision.txt) covers the 45 placements on the front of the base board. On the base board J2/J3 are fitted by hand. The Core has 232 machine parts and 3 manual ones, the contact board 22 machine parts on the back and 2 manual ones. The [assembly list](assembly.csv) and the [manual assembly](manual.csv) have to be used together. |

The [catalogue record](sourcing.csv) does not guarantee stock. On 26 December every part of the three boards showed stock for five sets; the smallest were the Dock's input switch TPS259474ARPWR C3662807 with 75 pieces and the Core's TLV75518PDRVR C2868686 with 133. Read it again before the order is paid. Use no substitute without verifying the processor's revision and the resistor's tolerance and temperature coefficient.

The Core's R314, R315 and R508 stay empty. The standard paste Gerber of the front has openings for these three footprints. The [additional top stencil](revision.txt) removes only these six openings. The 842 openings for the 232 parts to be placed were compared with the standard output. In the order archive the [verified stencil](CAM.md) takes the place of the standard layer directly. The archive has no paste layer for the Core's back: its parts are soldered by hand.

For the [factory's review](factory.txt): 233 via centres on the Core and 4 on the base board lie in SMD copper. Get CAM approval for planar filling and capping, the real stack-up, the impedance coupons, the mask and the narrow pads. The [additional hole screen](dfm.txt) is clean on all three boards. Positions, angles and sides were matched [with KiCad's output](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad). Also check the factory's preview of the physical pin 1 and the polarity.

### Light line

| Subject | Result |
|---|---|
| Circuit | U10 on the base board gives 5 V over a wire of its own. On the contact board [U2](../../docs/reference/tps2553.pdf) turns it on with V_ACC (GPIO13, over R107) and limits it to 1.02–1.21 A; its fault output goes over P1.b8 to the Core's GPIO12 and is low while U2 limits. C104 470 µF carries the pulses. J2 is a JST S3B-PH-SM4-TB: 1 5 V, 2 data, 3 GND, 2 A per contact. The data come from GPIO22 over P1.b11, [U1](../../docs/reference/sn74lvc1t45.pdf) raises them to 5 V, and they leave through R102 470 Ω. |
| Copper | The path of the LED current from J1 to J2 has been [calculated](dock-paths.txt) at 1.21 A. |
| Dock current | The LEDs average 1 A in total, in every case. One colour with 0.6 A and the rainbow with 0.9 A are at full brightness. White is fixed at 56 % because of its heat. If all LEDs turn on and off together, C104 falls by 0.3 V at 4 kHz, 0.6 V at 2 kHz and 2.9 V at 400 Hz: the strip's pulse frequency has to be measured. [Report](light.txt), [example firmware](../../hardware/firmware-reference/revd_dock.h) |
| Heat | 5.1 W at 1 A, 15 W per metre, in the Dock and not in the Core. [Estimate](light.txt): the strip is 38–50 °C above the room with the aluminium tape and 67–84 °C without it. The shell has to be ASA and the ring clear PC, PETG is at its limit. The model of the body does not include the Dock's heat. |
| Heat cut-off | The thermistor TH101 and [U3](../../docs/reference/tps3700.pdf) turn U2 off without software when the contact board reaches 80.8 °C, [77.6–84.1 °C](dock-heat.txt) with all tolerances, and also when TH101 is open or shorted. In the cold it stays on down to −15 °C at least. The Core reads the same temperature at P1.b9 and applies the [heat rule](../../docs/design-spec.md#temperature-and-power-management). |
| Mechanics | Channel, ring and strip overlap with no part. There is a gap of 0.15 mm between the ring's lip and the Core. [Report](mechanical.txt). The strip's thickness of 1.30 mm is an assumption. |
| To be measured | The LEDs' current and pulse frequency, the temperature of strip and shell, even light, U2 at a short circuit, the Wi-Fi range with the strip, and ESD. [Plan](../../docs/rev-e-bringup.md#light-line) |

Without the strip everything but the light line works.

### Speaker

| Subject | Result |
|---|---|
| Parts | [FUET FS-1340](../../docs/reference/fuet_fs-1340.pdf), C482342, 8 Ω, 1.0 W, surface-mounted. [MAX98357AETE+T](../../docs/reference/max98357a.pdf), C910544. About 0.8 W at full level with the schematic's gain of 6 dB. |
| Current | Full level needs a peak of 0.5 A. In the Dock it is free. −6 dB at most when the Core is fed over its own USB-C by a source weaker than 3 A, or when a device in the rear socket draws current from P1.b12. With the highest gain, 6.8 Ω, 4.2 V and an assumed efficiency of 88 % the peak at −6 dB is 149 mA. |
| Mechanics | There is no overlap between speaker, body, panel, tail and contacts. 0.37 mm nominal are left between the speaker and the panel's tail. The air chamber and the board's way into the body have been [tried](insertion.txt). |
| To be measured | Reflow soldering, quality and level of the sound, tightness of the foam, effect of the magnets, peak current. None has been tried. [Plan](../../docs/rev-e-bringup.md#speaker) |

## 4. Results and open work

- [KiCad 10.0.9](checks.txt) gave zero ERC/DRC findings, zero broken connections and zero differences from the schematic on three boards. The report also lists the categories that are not active. 882 / 156 / 92 schematic pins were compared on the Core, the base board and the contact board. The checks of [GPIO](pinmap.txt), [connections](netlist.txt) and [FPC](fpc.txt) passed. The [build from scratch](rebuild.txt) matched exactly.
- [Layout](layout.txt): 191 checks passed, 0 errors, 0 warnings, 1 open project exception and 76 lines of information. [Deliberate faults](negative.txt) were rejected. The judgement of narrow pads and manufacturability goes on for the P4's six short power exits.
- In the [calculation of sudden plugging](hotplug.txt) with 108 assumed cases J1's line reached 10.2 V at most when plugged at 5 V, and 18.4 V with contact bounce at 9 V: below the 23 V U11 is made for. A dead short behind U11 lets J1 jump to 24.3 V once, when U11 cuts; C117 there stands 25 V, C131 50 V, U11 28 V. The converters behind U11 see its slow ramp only. The [example firmware](profile.txt) was tested.
- [Copper](copper.txt), [static tolerances](power.txt), [transfer](transient.txt), [PDN](pdn.txt), [impedance](impedance.txt) and [sensitivity of the cross-sections](sections.txt) were calculated again. In spite of the common supply RMII's high level has zero margin in the worst case on paper. The [panel current](panel.txt) with R409 5.62 Ω is 33.12–39.54 mA within the initial tolerance. Check the brightness when cold and hot, the dips of 3V3, the RF transmission and the resets.
- The [normal](thermal.txt) and [high-load](thermal-stress.txt) estimates and the [model of the body](housing.txt) were renewed. At an ambient of 25 °C, with 2.88 W lost on the board and the assumption that the rear gives off only a quarter of its heat, the PCB's average is 94.6 °C. This is a scenario for sensitivity. The real temperature, the semiconductors' junction temperature and the safety to touch have not been measured. Current does not dim screen, sound or light. The [example firmware](profile.txt) turns the light off and the screen down to 40 % in a very hot room and brings both back when it cools. At 95 °C it turns everything off as a protection. Do not keep up the full load for long before the thermal limit is measured.
- The tools for [measurement files](scope-selftest.txt) and [timing](timing-selftest.txt) were tested with synthetic data. No physical measurement has been made.

### FLASH supply

**V8 is open.** For U1.71–U1.30 the project's target is 10 mm, the straight distance between the centres 10.65 mm and the track length 11.32 mm. The two parallel branches were not changed. The [DC calculation](flash.txt) gave 6.765 mΩ at 20 °C with a mesh of 0.0125 mm. This result does not explain the supply noise under RF and flash load. Measure at C222, C209 and U3.8.

### Limits of the models, and repeating the work

Two field sections of the Core with [openEMS](em.txt) and six converter scenarios with [ngspice](buck.txt) were solved with the board Core E5. Their [inputs](model-inputs.txt) were compared with the final board. The [waveform windows](waveforms.txt) were judged with the copper losses. These field sections do not cover the Dock's boards. The verification of 100BASE-TX through cable and socket is open.

The [commands to rebuild](../../README.md) are on the main page. The full run also makes the two long solutions. `python3 tools/reve_delta.py` needs E5 (`07f80b0`) in the Git history. The [orientation check](../../tools/reve_keying.py) runs while the STEP and print set is made. The [check of the output](../../tools/reve_checks.py) is part of the fast run too.

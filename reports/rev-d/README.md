# Maratus Core and Dock · Rev D engineering review

21 December 2026 · `codex/core-dock-rev-d` · Rev C base `bc4bb3e` · KiCad 10.0.9

**Decision — hold series production.** The electrical connections, the layout, the manufacturing sources and the numerical checks were updated on this branch. Before a prototype order, the following are needed: sourcing of the processor, the manufacturer's written manufacturability answer for this stack-up and these pads, a layout review of the P4 supply exits and the firmware's safe start-up behaviour. The first batch should be for measurement.

[Design specification](../../docs/design-spec.md) · [Layout and exceptions](../../docs/layout-brief.md) · [Prototype measurement plan](../../docs/rev-d-bringup.md) · [PCB digests](boards.sha256) · [Schematic and input files](inputs.sha256) · [Assembly](assembly.csv) · [Hand assembly and cable](manual.csv)

## Decisions at a glance

| Priority | Done in Rev D | Open acceptance criterion |
|---|---|---|
| 1 | The IP101GRI and the P4's RMII GPIO supplies are on the same low-noise regulator. C510 22 µF | At start-up, the two sources and the reset order, the TX high-level margin, 3.135–3.465 V at the PHY pins |
| 1 | For the C5's transmission, 66 µF of extra capacitance on the main rail and two local 100 nF. The 2.93 V reset supervisors were kept | 3.0–3.6 V at the P4 and C5 pins under all conditions. There must be no reset, data error or reverse current during transmission and source transfer |
| 1 | The Dock's current limit changes in hardware with the 1.5 A and 3 A advertisement. U5 withstands a high input voltage | Measure the source class, BC1.2 detection, load sharing, the loss of one spring, hot plugging and the restricted firmware profile |
| 1 | Seven RMII tracks were widened. Four internal supply connections were shortened. Six of Rev C's seven layout exceptions were closed | Six short supply exits and one project deviation are open. CAM approval is needed for via fill, the narrow pads, impedance and assembly |
| 1 | Testable C examples for the temperature and power policy were added | They have to be wired into the application firmware. The processor, radio and surface temperatures have to be monitored, above all when enclosed and when plugged into the Dock |
| 2 | The panel's 20 connections, the cable direction and the backlight current were recalculated. The drawer changed | The real panel, the contact side, the rear cable, the backlight brightness and the output pulses have to be checked |

**Layers.** The Core was left at 8 layers and 1.2 mm, the Dock base board at 4 layers and 1.6 mm, the contact board at 2 layers and 1.2 mm thickness. The inner layers give an unbroken return and supply area. The layer count alone does not solve the QFN pad pitch, the source current, the display driver's tolerance and the heat removal. In this revision these were addressed separately.

**Power.** The RJ45 carries 10/100 data. The Dock needs regulated 5 V USB-C. There is no built-in PoE receiver. For an installation with a single Ethernet cable, use the short USB-C power and Ethernet data outputs of a suitable, isolated and active PoE splitter. The splitter's 5 V port must also report the current allowance correctly. Passive PoE and high-voltage PD must not be applied.

## How the audit was done

First the pin functions and power domains were checked, then the match between schematic and PCB, orientation and cable, then the copper and the models. The earlier calculation sheet and the old reports were not used as an acceptance threshold. The existing manufacturing scripts and some analysis models were kept, with adaptations. New pin comparisons, tolerance calculations, a different cross-section solution, and physical pad and cable counts were added. This work does not provide a manufacturer's review or a second laboratory verification.

| Scope | Actual output and its limit |
|---|---|
| [Schematic and PCB](checks.txt) | For the KiCad ERC and DRC rules that were run: zero findings, zero unconnected items and zero schematic–PCB differences on the three boards. The categories disabled in the project are listed in the report. It is not claimed that every KiCad category ran, the default warnings included |
| [Pin functions](../../hardware/inputs/rev-d-pin-functions.csv) | Schematic/PCB pin matches: Core 834, base board 180 and contact board 30. Of these, 409, 114 and 28 respectively are compared with a separate function table. Passives and multiple pads are checked separately |
| [Pin map](pinmap.txt) and [connections](netlist.txt) | Zero errors in 36 and 56 checks. Core: 266 items, 210 nets. Because the same misreading can remain in both the schematic and the map, the critical pins are also in the physical acceptance plan |
| [Layout](layout.txt) | 191 passed checks, 0 errors, 0 warnings, 1 open project exception and 76 information lines. The [deliberate fault test](negative.txt) rejected a missing C231/C248, C248 connected through the plane only, a MIPI/FLASH break, and breaks or narrowings in single FLASH branches |
| [Manufacturing](handoff.txt) | The front side's machine-assembly part codes, quantities, placement references and the Gerber sets with 8/4/2 copper layers were compared. The [extra DFM scan](dfm.txt) found no violation of the 0.20 mm hole–copper rule. The manufacturer's opinion is still needed for the [narrow pads](factory.txt) |
| [FPC](fpc.txt) | 20/20 consistent with the front views of [Startek v1.2 p.6–7](../../docs/reference/KD040WXFID017_spec_v1.2.pdf) and [Hirose](../../docs/reference/hirose_fh34.pdf). With two folds and assembly without twist, J2.1 meets panel pin 20. Panel pins 4 and 2 are the backlight's plus and minus terminals respectively |

## 1. Core supply, start-up and RF load

**Separate Ethernet supply.** [IC Plus IP101G R01, tables 10–11 and 14](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=56) is a preliminary data sheet. The lower limit for VDDIO and AVDD33 is 3.135 V. [Espressif P4 table 5-2 and DC characteristics](https://documentation.espressif.com/esp32-p4_datasheet_en.pdf) and the [C5 module](../../docs/reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) allow the main 3.3 V supply to fall to 3.0 V. With the old shared supply, the PHY could leave its specified range while the ESP kept running.

[U17 TPS7A2033PDBVR](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) is fed from 5V_SYS; its EN is tied to the main 3V3. The range of 3.2505–3.3495 V under the chosen accuracy conditions leaves 115.5 mV in each direction before copper losses. Leaving the P4's IO4/6 supplies on the main rail would, at opposite ends of the tolerances, put the P4's output guarantee below the PHY's requirement, by 0.8 × (3.219 − 3.3495) = −104.4 mV. U1.62/96, C220/C232, R214/R215, R512 and the strap resistors are now fed from the same source as the PHY.

**Remaining weakness.** The P4's VOH minimum and the PHY's VIH minimum are 80 % of their own supplies. On a shared ideal source the extra DC margin guaranteed in the forward direction is **0 mV**. Voltage drop and return difference can reduce it further. This says nothing about the measured value of the real high level. Measure the transmit and receive levels, and the setup and hold times, at the receiving pin under traffic. Do not power the UART and the external GPIOs of the same banks while the board is off. U17 has to be fitted also for use with Ethernet disabled.

The [U17 calculations](power.txt) assume 60 mA for the PHY and 20 mA for the P4 IO. C509 4.7 µF, C510 22 µF. Of the nominal 42.40 µF on the output in total, 24.14 µF remains under voltage, and 16.41 µF with a further 20 % tolerance and 15 % temperature derating. TI's effective limit is 0.47–200 µF, ESR at most 100 mΩ. Assuming 25 mΩ and a full current deficit of 80 mA, the result is 3.1822 or 3.1510 V after 20 µs, and 3.1159 or 3.0535 V after 40 µs. **The 40 µs scenario does not pass.** The duration is an assumption. At the highest capacitance, charging in 1 ms needs about 170 mA plus the load. The start-up time measured in the data sheet with 1 µF and 1 mA is no guarantee for this board. Do not use the processor IO groups tied to U17 with a heavy external load. In the 260 mA upper scenario the regulator alone can dissipate about 0.52 W.

**Main 3V3.** The [TPS62130](../../docs/reference/tps62130.pdf) output is 3.303 V nominal with R119/R120. The power-save scenario, feedback current and initial tolerances included, is 3.2190–3.4038 V. This data-sheet point applies to the 22 µF condition. After C306–308 and C309/310 the board has 161.6 µF nominal, about 101.26 µF under DC voltage. With half the module's internal capacitance added, 117.96 µF. The spread of the MLCC model and the real load step have to be measured.

The 2.93 V choice of [TLV803E](../../docs/reference/tlv803e.pdf) for U10 and U16 is kept. The highest falling threshold is 2.9886 V, below the ESP's operating limit. Seeing no reset is not enough evidence for acceptance. The [voltage transient model](transient.txt) and the [current deficit scan](radio.csv) test different questions. In the first, about 3.195 V was calculated for a 403 mA transmitter step. In the second, assuming the minimum starting value, 25 mΩ and no new current at all for 20 µs, the board alone gives 3.1293 V, and 3.1406 V with the module's contribution. The transmission time and the regulator's current deficit time are different quantities.

**Source handover.** For the [TPS2121](../../docs/reference/tps2121.pdf) with an ideal ST, taking and releasing the rear input happen nominally at 4.604 and 3.995 V. The [corner calculation](power.txt) also uses an assumed ±40 mV for the comparator. Measure the plugging order of the two sources and the reverse current between them. On the [supply gap curve](transfer.svg), with a 4.60 V start, 22 µF effective capacitance, 1.8 A and a 20 µs interruption, 5V_SYS can fall to about 2.93 V. This stress example does not show that U6 produces such an interruption. The P4_EN RC delay can lag behind the supply on fast drops. Test the hardware brownout function, the integrity of stored records and the recovery from faults.

### Converter waveforms and copper

In the [ngspice results](buck.txt) 12 checks passed and 27 observations were recorded. Compared with figures 9-20, 9-32 and 9-33 of the [TPS62130 data sheet](https://www.ti.com/lit/ds/symlink/tps62130.pdf), TI's SLVM436C model gives about 1 % less frequency, 50 % less undershoot and 36 % less overshoot. The undershoot was scaled by 2.00 and the overshoot by 1.55. These are engineering factors based on the reference graph. For the C5's +403 mA step the lower value is 3.283 V, for the full step 0.3 A → 1.31 A it is 3.255 V, and when the load is released the upper value is 3.339 V. These figures were calculated with the nominal feedback setting.

For the [TLV62569](https://www.ti.com/lit/ds/symlink/tlv62569.pdf), an inverter line in the SLVMBW3A model that drove the LDRV node twice was removed in the ngspice adaptation. The [source and method](../../tools/sim_buck.py) are open. The largest difference in the reference circuit comparison is 29 %. The P4's dynamic adjustment through FB_DCDC is not modelled. In three VDD_HP states, 1.181–1.233 V was seen for 0.2 A → 1.16 A and for the release. The external feedback network for [Espressif v3.x](../../docs/reference/esp32-p4-chip-revision-v3.x_user_guide_en.pdf) is fitted. Measure the voltages at start-up and under firmware control separately.

The [second calculation](waveforms.txt) also adds the initial DC corners and the [copper losses](copper.txt) to the stored transition windows sampled at 10 ns. At U2, 3.1689–3.4410 V for 3V3 with 2.3 mV out and back; at U1, 1.1203–1.2585 V for HP with 14.1 mV. They stayed within 3.0–3.6 V and 0.99–1.30 V respectively. The real C5 current, component temperature, HP trimming, package and full capacitor spread were not modelled together. No lower or upper bound covering all possible loads can be drawn from it.

[3V3 waveforms](buck-3v3.png) · [HP waveforms](buck-vdd_hp.png) · [U13 reference](buck-sheet-tps.png) · [U4 reference](buck-sheet.png) · [Comparison of the geometry and circuit values given to the model](model-inputs.txt)

The [PDN calculation](pdn.txt), with a capacitor-and-via approximation only, found 140 mΩ for HP at 200 MHz, and 225 mΩ when the via inductance is doubled. The 95 mΩ project target is exceeded. The peaks between capacitors are 49 and 72 mΩ. The manufacturer publishes no PDN curve for this board. Spreading the 1.16 A full load step over the whole of 200 MHz is also a rough scan. The real load spectrum and the local voltages have to be measured. Despite the information class in the raw report, this item is kept open.

## 2. Dock input limiting

[16 logic combinations](power.txt) were scanned for the states of [TI TUSB320LAI Table 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf) and [BQ24392 Tables 1–2](../../docs/reference/bq24392.pdf). When OUT1 is low, the branch enable comes in through D3; when both outputs are low, the extra limit resistor comes in through U7 and Q3. Thanks to [D3](../../docs/reference/bat54ws_diodes.pdf), Q2's BC enable does not drive CC_OUT1. The [U7 NOR](../../docs/reference/sn74lvc1g02.pdf) output goes high only in the CC 3 A state. D4 protects the D± lines. This logic does not test the switching time, the analogue thresholds or contact bounce.

| Source | Enable | U6 total current setting | Calculated range |
|---|---|---|---|
| Default USB or SDP, no extra allowance | Off | — | — |
| Type-C 1.5 A or a suitable BC1.2 DCP/CDP | On | 1.54 kΩ → 1.339 A | 1.220–1.460 A |
| Type-C 3 A | On | 1.54 kΩ ∥ 4.02 kΩ → 1.836 A | 1.673–2.003 A |

[TPS2595 equation 4](https://www.ti.com/lit/ds/symlink/tps2595.pdf) was used with the resistors' ±1 % tolerance and an additional **assumed ±8 % accuracy**. These ranges carry no TI guarantee. On the 1.5 A side the estimated margin left to the source is only 40 mA. Also measure U4 and the other currents on the input side. Even with a 3 A current advertisement, the board was not designed for a 3 A continuous load. The BQ24392 may also allow some proprietary charger signatures. It cannot be concluded that every USB-A adapter or ordinary PC port is suitable.

With [TPS2553 equations 1–3](https://www.ti.com/lit/ds/symlink/tps2553.pdf), 1.076–1.264 A per branch was calculated for 22.1 kΩ ±1 %. In the [120 steady-state cases](dock-paths.txt), with J1 at 4.75 V, 85 % efficiency and 50/150 mΩ of extra resistance in the branches, the results are as follows. The cable return, the copper of two PCBs, the limiters, the Core's selector, the processor, the radio and the PHY are in this calculation.

| Light and sound | A / B current | Estimated total input | 5V_SYS | Reading at the low current setting |
|---|---|---|---|---|
| 100 % and sound | 0.800 / 0.547 A | 1.352 A | 4.269 V | Exceeds the lower corner by about 132 mA |
| 100 % silent | 0.702 / 0.480 A | 1.186 A | 4.328 V | About 34 mA left |
| 80 % silent | 0.666 / 0.455 A | 1.126 A | 4.350 V | Low profile |
| 20 % and sound | 0.655 / 0.448 A | 1.108 A | 4.356 V | Low profile |

The [example firmware](../../hardware/firmware-reference/revd_dock.h) uses 5V_SYS and the verified source information. At start, 80 % lighting, 20 % with sound. If the voltage is high enough, 100 %, and 40 % with sound. Before starting the sound it dims the light and waits 10 ms. V_ACC stays off. No new data line carrying the current allowance was added. The P4 alone does not read the 3 A advertisement directly. Losing one spring can still cause the load to be cut.

**Plug-in pulse.** For [96 input cases](hotplug.csv) the [raw VIN peak](hotplug.txt) reaches 7.628 V. In 69 scenarios 6 V is exceeded, in 50 scenarios 7 V. Staying below the 20 V absolute limit of U6's input does not mean that the output is verified. There is no dynamic model of U6's output. A limiting onset of 5.5–5.9 V gives no guarantee for a short peak.

For this reason the [TPS70933DBVR](https://www.ti.com/lit/ds/symlink/tps709.pdf) was used for U5. The IN operating limit is 30 V. EN open, C106 1 µF, C107 4.7 µF. C107 is estimated at 3.27 µF, 2.50 µF with temperature and tolerance derating. The effective lower limit of §8.1.1 is 1.5 µF. The ESR has to be measured. For U2/U3 on VSAFE the upper operating limit is 6.5 V and the absolute limit 7 V. The BQ24392 on raw VIN needs to see 4.75–5.25 V during detection. No adapter other than 5 V may be used.

## 3. Signal integrity and layout

The [Espressif PCB guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) and the [measured layout](../../docs/layout-brief.md) are given side by side. On RMII the narrow sections of seven lines were widened to 0.152 mm. In the nominal 2D cross-section, 51.69 Ω was found instead of the old narrowing's 61.96 Ω. The clock branches are 40.71 / 40.75 mm. For 50 MHz, IP101G Table 17 asks for 4 ns TX setup and 2 ns hold. The Table 18 RX delay is at most 12 ns. Measure the receiver and transmitter ends with the real clock.

The [cross-section calculations](sections.txt) and the [second method](impedance.txt) are for nominal straight conductors. DSI 39.6770–39.8448 mm; with the series parts and the branches counted, the USB-C service difference is about 25.8 mil in each of the two plug orientations. SDIO −22 to +29 mil against CLK. Layer transitions, series elements, the USB switch, FPC, contacts and real cable losses need a full channel measurement.

**High-speed transitions.** The [openEMS results](em.txt), [DSI D1](dsi-d1-inner.csv) and [Ethernet TX](eth-tx-via.csv) examine only two small regions. In the [final PCB comparison](model-inputs.txt) the stack-up, via and port data matched. In the ETH region the largest area difference in the integer polygon comparison is 1.44 × 10⁻⁷ mm². The [solver warnings](em-warnings.txt) reported three small time steps and eight unused copper boxes. Their numerical effect was not separated out. The model has no conductor loss and the solder mask is assumed. The single-line impedance reference check gives 58.89 Ω, the analytical value is 59 Ω. In the 0.1–2.5 GHz scan the largest differential reflection is −18.5 dB for DSI and −17.2 dB for Ethernet. Up to 1 GHz the reflections are −25.4 and −23.2 dB respectively. No eye opening for the whole channel, EMI or Ethernet compliance can be derived from these.

**Open geometry.** The exits at U1.26/54/91 have 0.298 mm of copper, those at U1.75/76/77 0.254 mm. The P4 guide recommends 0.508 mm for the VDD_HP main tracks and for VDD_LDO and VDD_DCDCC. With a 0.35 mm pitch and 0.20 mm pads, starting this width right at the pad centre runs into the neighbour. Espressif's opinion should be sought for U1.75 and U1.77 above all. The [supply exits and neighbouring pins](../../docs/layout-brief.md) were examined separately.

In the [copper calculation](copper.txt), in the 1.16 A scenario shared equally over U1's four HP inputs, the highest outgoing loss is 15.2 mV in the first Rev D and 13.8 mV in the final layout. The U1 return in the separate GND scenario is 0.3 mV. The sum of these two assumptions was used in the waveform scan. The calculation inputs are nominal copper thickness, an assumed 18 µm hole plating and 20 °C. The inductive loss during fast changes is not included in this DC calculation.

**V5 closed.** The path between U1.75 and C248 went from 5.04 mm with two vias down to a direct 2.89 mm. C247 0.55 mm, C226 2.47 mm. The project targets are 3 mm for C248, 1.5 mm for C247 and 2.5 mm for C226 respectively. In all three the track between the pads stays on the top layer. The power vias tied to the 3V3 plane are also kept. The earlier C248 exception was removed.

### FLASH supply

The [before and after](supply-routing.svg) picture shows the KiCad tracks and pads at the same scale. **V8 open.** The horizontal and vertical differences between the pad centres of U1.71 and U1.30 are 8.20 and 6.80 mm. The shortest straight line is 10.65 mm. The project target is 10 mm. Without the via depth, the real path went down from 13.00 mm to 11.32 mm. Espressif does not give this numerical length target. V8a tests the B.Cu and In2.Cu branches, which share two vias, one by one. In each of the two branches, 8.739 mm of the 9.639 mm is 1.10 mm wide. There is no redundancy against a fault of a shared via.

| [DC resistance model](../../tools/revd_flash.py) | [First Rev D, a681800](flash-a681800.txt) | [Final drawing](flash.txt) | Reduction |
|---|---:|---:|---:|
| U1.71 → U1.30, processor's flash input supply | 12.064 mΩ | 6.765 mΩ | 43.9 % |
| U1.71 → U3.8, external memory supply | 41.889 mΩ | 37.105 mΩ | 11.4 % |

On each PCB the VDD_FLASH copper and the via barrels were solved at 20 °C with nominal layer thicknesses and an assumed 18 µm hole plating. Each load was examined on its own. The table has the 12.5 µm grid results. On a 25 µm grid, U1.30 gave 12.168 and 6.877 mΩ. The percentages apply to the supply copper only. Package, LDO, return path and dynamic behaviour are not in the model. The [PDN approximation](pdn.txt) does not give a full-field solution of the two parallel branches either. Voltage and ringing have to be measured at the same time at the C222 and C209 terminals and at U3.8.

For a new result run `python3 tools/revd_flash.py`. To compare with the old board, use `git show a681800:hardware/core/maratus-core.kicad_pcb > out/revd/core-a681800.kicad_pcb` and then `python3 tools/revd_flash.py out/revd/core-a681800.kicad_pcb`. The report begins with the SHA256 digest of the PCB concerned.

## 4. Display and temperature

**Full brightness.** [Startek v1.2 §5.4](../../docs/reference/KD040WXFID017_spec_v1.2.pdf) gives 35 mA minimum and 40 mA typical. Above 40 mA the backlight's lifetime can be shortened. So 40 mA was taken as the project target. [TPS61169 p.5 and §7.2.2](https://www.ti.com/lit/ds/symlink/tps61169.pdf) gives 188–220 mV at full duty at 25 °C and above. The [R409 calculation](panel.txt), with a ±1 % resistor and a 2.5 µA FB margin, needs at most 5.318 Ω for 35 mA and at least 5.556 Ω for the 40 mA target. The ranges do not overlap.

I kept the value of 5.62 Ω with lifetime and load in mind. At full duty the initial range is 33.118–39.544 mA. With the [0603 temperature coefficient](../../docs/reference/uniroyal_thick_film_0603W.pdf), the +60 K scenario is 32.726–40.024 mA. Some panels may not reach the expected brightness. The data sheet does not give 40 mA as an absolute upper limit. If 35–40 mA is to be a firm requirement in every unit, a driver with a tighter tolerance or a per-unit current and brightness calibration is needed. This VREF range must not be carried below 25 °C.

The [L401 order code](../../docs/reference/coilcraft_lps4018.pdf) is LPS4018-472MRC, 4.7 µH ±20 %. In the order, the MRC of the assembly list has to be used instead of the old ML suffix in the schematic's value text. For [D401](https://www.onsemi.com/pdf/datasheet/mbr0540t1-d.pdf#page=2), the 40 V reverse rating leaves only 1 V of extra margin over the highest value, 39 V, of U8's open-load detection. The 1 A repetitive current rating belongs to a 20 kHz square-wave condition. Calculated cases that reach 0.846 A do not prove adequacy at MHz. Do the test with the panel removed on a safe load fixture. Record the LED_A and BL_SW peaks, the C404 ripple and the LED current separately.

**Thermal decision.** The [nominal load with copper spreading](thermal.txt), the [high load](thermal-stress.txt) and the [closed housing model](housing.txt) use different physical approaches. The maps show the local rise over the inside air. The closed housing calculation gives average PCB and surface values over room temperature. Do not add these two results together.

| 25 °C room, assumed rear-face heat rejection | State | Average PCB | Panel | Rear face | Glass |
|---|---|---|---|---|---|
| 100 % | Normal | 54.0 °C | 45.4 °C | 40.7 °C | 43.9 °C |
| 100 % | High | 74.1 °C | 54.3 °C | 50.8 °C | 52.1 °C |
| 50 % | High | 83.5 °C | 58.4 °C | 64.6 °C | 55.9 °C |
| 50 % | Half light only | 79.2 °C | 53.8 °C | 61.8 °C | 51.7 °C |
| 50 % | Light, CPU and radio reduced | 64.1 °C | 47.2 °C | 51.9 °C | 45.6 °C |
| 25 % | High | 94.2 °C | 63.0 °C | 80.4 °C | 60.1 °C |

The rear-face factors are not a measured Dock covering ratio. They are a sensitivity test for outer convection and radiation. The Dock's own loss, the local contact conduction and the real air flow are unknown. These cannot be used as junction temperature, touch safety or the product's ambient limit. The [normal load map](thermal.png) and the [high load map](thermal-stress.png) help to choose measurement points.

The [heat example](../../hardware/firmware-reference/revd_thermal.h) asks for a valid measurement from two chips. At 65 °C it asks for at most 50 % light, silent operation and a lower processor/radio load. At 75 °C it asks to switch the light off and stop the work that is not needed. Below 60 °C one step recovers per 20 consecutive seconds. These thresholds are a project choice. The [C tests](profile.txt) test the logic only. The product firmware, the drivers and the radio power policy have to be integrated in a separate repository. There is no claim of a thermal shutdown implemented in hardware.

## 5. Manufacturing, mechanics and sourcing

- The [JLCPCB general limits](https://jlcpcb.com/capabilities/pcb-capabilities) publish a minimum SMD pad of 0.25 × 0.25 mm. Including the thin exits in the manufacturers' package patterns, 186 physical pads on the Core and 16 on the base board are smaller in at least one dimension. Widening the P4's pads blindly reduces the clearance at the 0.35 mm pitch. Do not order without CAM and assembly approval specific to these parts.
- By the [via fill guide](https://jlcpcb.com/help/article/via-in-pad-pofv-guide), the target of a via pad of 0.35 mm or more at a 0.20 mm drill is met. 214 Core vias and 60 base board vias whose centres fall on numbered SMD copper were counted. Partial overlaps are outside this count. Verify the resin fill, planarization and copper capping, and the final stencil. The [detailed pad listing](factory.txt) assessed physical parts that share the same number separately.
- The [mechanical check](mechanical.txt) found no nominal overlap between the modelled parts. 12 Core items were represented by simplified boxes, and some components in the Dock by their outer volume. The missing STEP models cannot be credited with the accuracy of the manufacturer's geometry. There is 0.37 mm of margin at the wide area of the FPC, 0.50 mm under the panel and 0.71 mm above the base board. Behind the contact board, check the real wire bend, the solder, the magnet force and the spring stroke. The [Rev D drawer](../../mechanical/dock/maratus-rev-d-drawer.stl) is for this base board.
- [Machine assembly](assembly.csv): Core 227 and base board 32 line items. [Manual work](manual.csv): Core 3, base board 18, contact board 16 references. P1 has **20 separate flat targets**, facing **14 springs**. The PHR-8 housing is at the J3 end. At the other end eight wires are soldered to J1. Eight SPH-002T-P0.5S crimps were added as an option for the [JST PH](../../docs/reference/jst_ePH.pdf). The 2 A rating applies to AWG24. The fuse, wire, spring and contact sharing have to be verified separately. Also add the panel, antenna, cable cut length and mechanical materials to the purchasing plan.

### Stock check

The [21 December JLCPCB catalogue record](sourcing.csv) showed 80 of 85 different codes in stock and five without stock. This is only the page status. Quantity, lead time and the suitability of a given production lot were not verified. No order was placed.

| Critical part | Sourcing action |
|---|---|
| Core U1 ESP32-P4NRW32X · C54540373 | No stock was shown at [JLCPCB](https://jlcpcb.com/partdetail/Espressif-ESP32-P4NRW32X/C54540373) and [DigiKey](https://www.digikey.com/en/products/detail/espressif-systems/ESP32-P4NRW32X/30310797). A written lead time or consignment has to be confirmed through [Mouser](https://eu.mouser.com/en/ProductDetail/Espressif-Systems/ESP32-P4NRW32X?qs=bDnubaabCY%252ByOK%2FxMNoznw%3D%3D) and Espressif's channel. Do not go straight back to the old P4 revision |
| Dock U1 TUSB320LAIRWBR · C132554 | [DigiKey lists the same code](https://www.digikey.com/en/products/detail/texas-instruments/TUSB320LAIRWBR/5722618). The assembly house has to be asked whether outside supply is possible |
| Core R111/R113 · C20014212 | 22.6 kΩ 0.1 % [Panasonic ERA-2VEB2262X](https://au.mouser.com/en/ProductDetail/Panasonic-Industry/ERA-2VEB2262X?qs=sGAEpiMZZMtG0KNrPCHnjRpfexHZHoPI8hfWtRVIdmqzw82%252BsB5%2F8A%3D%3D) |
| Core R120 · C4306675 | 10.1 kΩ 0.1 % [Vishay TNPW040210K1BYTD](https://www.digikey.com/en/products/detail/vishay-dale/TNPW040210K1BYTD/7659410) |
| Core R709 · C1704777 | 3.40 kΩ 0.1 % [Vishay MCS04020D3401BE100](https://www.digikey.com/en/products/detail/vishay/MCS04020D3401BE100/2801781). [TE CPF0402B3K4E1](https://www.digikey.com/en/products/detail/te-connectivity-passive-product/CPF0402B3K4E1/2729370) is only a candidate for review. It was not substituted without verification of tolerance, temperature coefficient and package |

When ordering the U2 module, match the v1.2 marking of C54951858 against [Espressif PCN20251201](https://documentation.espressif.com/PCN20251201_Upgrade_of_ESP32-C5_Series_Products.pdf) and the [local copy](../../docs/reference/espressif_PCN20251201_C5.pdf). The external 2.4/5 GHz antenna, connector and real cable have to be sourced.

## Re-verification

The [manufacturing sequence](../../README.md) covers the steps from the source scripts to the KiCad and CAM previews. In this audit the long solver runs ran in separate processes. After the last changes the digital checks and the related model checks were repeated. The geometry and component inputs of the long solver runs were [compared with the final board](model-inputs.txt). The [check sequence](../../tools/check_all.sh) runs the same steps in order. The [clean build test](rebuild.txt) rebuilt three PCBs, 12 KiCad schematics and 11 local library files in a separate folder without using a copied PCB, schematic or project library. All 26 files are identical byte for byte. The test used the same KiCad version, the installed libraries and the same Espressif submodule. Other versions need a new check. The stock query is a separate, optional step.

```sh
tools/check_all.sh digital
tools/test_revd_rebuild.sh
tools/check_all.sh all
sha256sum -c reports/rev-d/boards.sha256
sha256sum -c reports/rev-d/inputs.sha256
sha256sum -c out/fab/rev-d/preview.sha256
python3 tools/revd_sourcing.py
```

A zero exit code only means that the checks that were run completed. The test inputs of the [voltage](scope-selftest.txt) and [timing](timing-selftest.txt) software are synthetic. For physical prototype acceptance, the records in the [measurement plan](../../docs/rev-d-bringup.md) are missing.

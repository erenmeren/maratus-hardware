# Maratus Rev C · Independent review before fabrication

**21 December 2026 · Prototype candidate developed from Rev B ad78077**

**My decision is to hold the series production run.** Rev C turns the power and data paths between the three boards into a KiCad design that can be fabricated. Before the first small prototype order, the FPC orientation, the thin power exits, the fabrication stack-up, the fill and the stencil must be confirmed. No measurement was made on hardware. Zero resets at a source change, all simultaneous loads at full brightness and operation with all USB-A adapters cannot be guaranteed.

[Specification](../../docs/design-spec.md) · [Layout, stack-up and seven open deviations](../../docs/layout-brief.md) · [Schematic and PCB results](checks.txt) · [Assembly list](assembly.csv) · [PCB file hashes](boards.sha256)

## Connections first

A separate [expected connection list](../../hardware/inputs/rev-c-pin-functions.csv) was used for the manufacturers' pin tables, the package drawings and the intended function. The choice of part model, the view direction, NC, DNP, the source dividers, the sub-board cable, and the spring and target coordinates were checked separately. Past Excel results were not taken as acceptance limits. The earlier test tools were also run again on the new copper. The old model parameters, capacitor curves and current budgets contain assumptions. Manufacturer requirement, design target and scenario must be kept apart.

| Board | Layers | Pins in schematic and PCB | Expected function | Machine assembly | By hand | DNP |
|---|---|---|---|---|---|---|
| [Core](../../hardware/core/maratus-core.kicad_pro) | 8 | 815 | 404 | 219 | 3 | 3 |
| [Dock base board](../../hardware/dock-base/maratus-dock-base.kicad_pro) | 4 | 155 | 99 | 31 | 10 | 0 |
| [Contact](../../hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 | 30 | 28 | 0 | 16 | 6 |

With KiCad 10.0.9 under the active rules: **0 ERC, 0 DRC, 0 open connections and 0 schematic–PCB mismatches**. In total 1000 numbered pins were compared. For 531 of them there is a separate expected function. A single pin with several pads is counted once. The Core P1 row stands for 20 targets. 8/8 cable wires, 20/20 target positions and 14 fitted springs were checked. The categories skipped in KiCad are listed in each board's section of [the output](checks.txt). For example, the general check for missing courtyards is off. So the critical packages and the missing 3D bodies were treated separately.

[Pin map](pinmap.txt) passed 36 checks, [netlist](netlist.txt) 56. [Layout](layout.txt) passed 181 and produced 7 open exceptions and 74 information lines. The problems with four distant return vias and with the bottom-side reference were fixed. The remaining four V5 and three V8 deviations are [listed one by one](../../docs/layout-brief.md). In [the test on a temporary copy of the board](negative.txt), a missing C231 and a break in VDD_MIPI each gave an error on its own. The narrow-exit reviews of the P4's six power pins are risks in addition to these seven exceptions. Adding layers does not change the package geometry of these exits.

## 1 · Reset and the shared 3.3 V line

Core U10 and U16 are [TI TLV803EA29DBZR](../../docs/reference/tlv803e.pdf) open-drain supervisors. In the DBZ package: 1 GND, 2 RESET, 3 VDD. Each EN is monitored separately. With the 470 Ω series resistor and the 10 kΩ pull-up, the low level of P4_EN is about 4.5 % of the supply. The 2.93 V ±2 % falling threshold is 2.8714–2.9886 V; the highest release threshold, with hysteresis, is about 3.0334 V. Release delay 130–270 ms. The data sheet's typical 30 µs and maximum 50 µs detection delay belongs to the stated 10 % undervoltage condition. It cannot be concluded that every short pulse will be ignored.

| Unmeasured 3V3 example | Rev B margin to the highest reset threshold | Rev C margin to the highest reset threshold | Margin to the ESP's 3.0 V lower limit | Margin to the PHY's 3.135 V lower limit |
|---|---|---|---|---|
| 3.15 V | +8.4 mV | +161.4 mV | +150 mV | +15 mV |
| 3.08 V | −61.6 mV | +91.4 mV | +80 mV | **−55 mV** |

**The most limiting part is the PHY.** [IP101G R01 Table 10](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=56) gives 3.135–3.465 V for U7.13 VDDIO and U7.31 AVDD33. That document is a preliminary version. Confirm the final IP101GRI lot with the manufacturer. [The P4](../../docs/reference/esp32-p4_datasheet_en.pdf) and [the C5 module](../../docs/reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) need 3.0–3.6 V. The absence of a reset does not show that the PHY or the ESP stayed within its voltage limit. The low threshold raises the need for internal brownout detection and a clean restart on a fast loss of power.

For [U13 TPS62130](../../docs/reference/tps62130.pdf), R119/R120 are 31.6/10.1 kΩ ±0.1 %. 0.8 × (1 + 31.6 / 10.1) is about 3.303 V. In the [corner calculation](power.txt), the reference, the resistors and ±100 nA give a PWM result of 3.2354–3.3707 V. For PSM, the manufacturer's 22 µF condition gives 3.2190–3.4038 V. If 25 ppm/K × 65 K in opposite directions is assumed for the two resistors, the result is 3.2110–3.4122 V. These are static examples at the source end. The voltage and temperature curves of the physical capacitors under load, and the operating mode, are assessed separately.

### Independent droop sweep during C5 transmission

[C5 module Table 6-5](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf#page=33) gives a 403 mA peak for 5 GHz 802.11a, 6 Mbit/s, 16.5 dBm. The whole of this current was assumed to rise at once. I chose 2, 5, 10, 15 and 20 µs as the time during which the regulator cannot supply this extra current. Effective capacitances of 33/50/66 µF with an ESR of 10/25/50 mΩ made 45 [ngspice cases](radio.csv) in all. The results were also compared with ΔV ≈ ΔI × (ESR + Δt/C).

- Starting at 3.219 V, for 33 µF and 25 mΩ: 3.1478 V after 5 µs, 3.0868 V after 10 µs, 2.9646 V after 20 µs.
- Of the 45 runs, 24 crossed the PHY's lower limit, 3 the ESP's lower limit and 3 the highest reset threshold. These do not express a probability or a number of observed resets. Measure the real duration of the shortfall and the behaviour of EN.
- In the [copper solution](copper.txt), a drop over 3V3 of about 1.8 mV to U2 and 1.3 mV to U7 was calculated. The GND return, ESL, simultaneous load and a temperature margin are needed in addition. The [PDN](pdn.txt) small-signal model found 35 mΩ for 3V3 up to 200 MHz, and 57 mΩ with twice the via inductance. For the PHY, 84 mV / 403 mA is a budget of about 208 mΩ. For VDD_HP the intermediate peak at 13.3 MHz is 49 mΩ, while 140 mΩ is seen at 200 MHz. The project target of 95 mΩ is not met over the whole band. Below 100 kHz the loop, and at high frequency the package and the real distribution, can change the result.

## 2 · Operating limits of the Dock input

[Würth 7499010121A](../../docs/reference/wurth_7499010121A.pdf) is for data. The board has no PoE detection, classification, isolated power conversion or suitable cable-side connections. So I implemented the accepted two-cable option. Where a single long cable is needed, a short RJ45 and a regulated 5 V USB-C output can be taken from a suitable, isolated active PoE splitter. The splitter's current advertisement and voltage must be verified under load. Do not apply raw or passive PoE voltage to the board.

### Source and enable logic

- On [TUSB320LAI](../../docs/reference/tusb320lai.pdf) U1, PORT and EN_N are low, ADDR is open, the internal Rd is active. By Table 3, OUT1 is low for both the 1.5 A and the 3 A advertisement. R104/R109/R110 add up to 899 kΩ. Their ±1 % corners are 890.01–907.99 kΩ, within the allowed 855–920 kΩ. There is [TPD2E2U06](../../docs/reference/tpd2e2u06.pdf) CC protection.
- [BQ24392](../../docs/reference/bq24392.pdf) U4 works with GOOD_BAT high and D± port detection. Per Tables 1–2, when CHG_AL_N is low and CHG_DET is high, the enable comes through Q2. [AO3401A](../../docs/reference/ao3401a.pdf) Q1 turns the enable signal into the active-high PATH_EN. At start the outputs are meant to be off. Test the GOOD_BAT, CC and VBUS signals together in the new 3.3 V sequencing.
- [TPS259531DSGR](../../docs/reference/tps2595.pdf) U6 on the base board lies between the raw input and U2/U3 and [TLV75533P](../../docs/reference/tlv755p.pdf) U5. With 1 kΩ on ILM, about 2.04 A of secondary protection. dVdt is left open. The equal 10 kΩ divider for EN gives an upper limit of about 4.65 V in the 9.2 V input example. Test the auto-retry and over-temperature behaviour. U4 and the VBUS_DET branch stay on the raw VIN.
- The [TPS2553](../../docs/reference/tps2553.pdf) DBV switches U2/U3 have separate 39.2 kΩ ±1 % limit resistors. With TI's equations 1–3, the limit of one branch is about 0.6008 / 0.6648 / 0.7375 A. For two branches 1.2017–1.4750 A. With an assumed 5 mA auxiliary consumption, the smallest continuous margin left to the 1.5 A advertisement is about 20 mA. Start-up, faults and momentary overshoot are not included in this calculation. The same hardware limit also applies with a 3 A source.

| J1 condition | Expected result |
|---|---|
| 5 V Type-C, 1.5 A or 3 A advertisement | Both power branches switch on |
| USB-A → C, D+/D− connected, and a tested DCP/CDP of at least 1.5 A | Switches on by BC1.2 detection |
| Default USB current and SDP, no high-current signature | Branches stay off |
| Vendor signature such as Apple or TomTom | BQ24392 may enable. It cannot tell the real current capacity |
| Ethernet only | No power arrives |

The target at J1 is 4.75–5.25 V. BQ24392's recommended operating limit lies in this range. A USB-A cable with open D± and no current advertisement is not supported. The Dock has no external ESD array for D±. USB-IF compliance, ESD immunity and operation with all adapters have not been verified.

### Plug-in spike and branch sharing

The [96 ngspice runs](hotplug.csv) cover 5.25 V, a source plus cable total of 50/150/250 mΩ, 0.2–2 µH, an effective 2.5–6 µF and a 0.1/10 µs rising edge. With a simple linear model of [the D1 curve](../../docs/reference/smaj5.0a_vishay.pdf), the raw VIN reached at most 7.628 V. 69 cases exceeded 6 V, 50 cases exceeded 7 V. So I moved U5 and U2/U3 to VSAFE. For U6 at the 5 V condition, the typical turn-on delay is 149 µs and the slope 21.9 V/ms. [The model](hotplug.txt) has no transfer model of U6. The 5.5–5.9 V onset of clamping does not guarantee the maximum output pulse. Watch the recommended 5.5 V and absolute 6 V limits for U5 IN and EN, and the absolute 7 V limit for TPS2553 IN, above all on fast re-plugging. An absolute limit is not used as a design target.

The [Dock DC solution](dock-paths.txt), with copper at 20 °C, an assumed 18 µm via plating, two mesh resolutions and a balanced 1.10 A, found 4.79 mΩ shared J1–U6, 18.33 / 12.35 mΩ for each branch after the protection, and about 2.72 mΩ of shared GND. In the static calculation, Dock U6 53 mΩ, 135 mΩ per branch, a shared return wire of 50 mΩ, Core U6 100 mΩ and Core copper 25 mΩ were added to these. While current limiting is active, the sharing will not be linear.

The 3V3 stress budget, with P4 and HP input 430, C5 403, PHY 60, light 310, panel 30, 1V8 5, flash and others 50 mA, is **1.288 A**. Only individual values, such as the C5 peak and the panel's typical current, rest on a source. The assumption that the loads draw together, the 90 % efficiency, the PWM proportion and the sound scenario of an extra 150 mA on the 5 V side were not measured. The old figure of 1.11 A is a single example. V_ACC is off.

| J1, positive paths 50/50 mΩ | Load case | 5V_SYS | Sum of both branches | Most loaded branch |
|---|---|---|---|---|
| 4.75 V | Full light and sound | 4.334 V | **1.240 A** | **0.629 A** |
| 4.75 V | 55 % light | 4.431 V | 0.950 A | 0.482 A |
| 4.75 V | 5 % light and sound | 4.423 V | 0.974 A | 0.494 A |
| 5.00 V | Full light and sound | 4.605 V | 1.175 A | 0.596 A |
| 5.00 V | 75 % light | 4.682 V | 0.948 A | 0.481 A |
| 5.00 V | 25 % light and sound | 4.672 V | 0.978 A | 0.497 A |

At 4.75 V there is about a **38 mA shortfall** between the lower tolerance corner and full load. [The reference C code](../../hardware/firmware-reference/revc_dock.h) queues light and sound. [The test on the computer](profile.txt) covers timing and hysteresis. This example has not been loaded into a P4 application. The loss of a single contact, or an extreme imbalance such as 50/500 mΩ, cannot be fixed by firmware. One branch entering its limit does not by itself prove that the total will be cut. Whether the other branch takes the load, the reverse current and the temperature must be observed together. If full brightness is needed under every condition, do not take this version into series production before the hardware has a separate current limit by the source's advertisement and an arrangement for sharing.

## 3 · Core service port, display and power transfer

- [TPS2121](../../docs/reference/tps2121.pdf) selects between IN1, the rear VIN, and IN2, the Core VBUS. In the XREF feedback calculation, the return to the Dock is at a nominal 4.604 V and the exit from the Dock at 3.995 V. Because of the resistors, 3V3 and the assumed comparator offset, the real thresholds can shift. With both supplies plugged in at the same time, record with GPIO15 which source is selected. When one is plugged in, an uninterrupted takeover from the other is not guaranteed.
- [TPS3700](../../docs/reference/tps3700.pdf) and [TS3USB31E](../../docs/reference/ts3usb31e.pdf) disconnect the Core's service D± line according to VBUS. The Core's own USB-C input has no charging-port detection like the Dock's. On a direct PC connection, do not switch on high loads before the CC and USB permissions are verified. Examine back-feeding over USB and the plug-in order.
- In the [27 interruption cases](power.txt), 5V_SYS was taken as 4.60 V before the interruption, with an ESR of 20 mΩ. With an effective 33 µF and a 1.8 A load, the lowest value for an interruption of 5/10/20 µs is 4.291 / 4.019 / 3.473 V. In the 22 µF and 20 µs case, 2.928 V. These peak loads are meant above all for the sensitivity of the transfer and of external accessories. They cannot be read as a continuous current the Dock supports. The 1.11 A, 1.75 A and ideal-source cases of [the classic transient calculation](transient.txt) are for the Core directly.
- For [TPS61169](../../docs/reference/tps61169.pdf) and [Startek V1.2](../../docs/reference/KD040WXFID017_spec_v1.2.pdf), the nominal current at full duty is 204 mV / 5.62 Ω = **36.30 mA**. The old 5.1 Ω gave a nominal 40 mA. R409 was chosen as [0603WAF562KT5E](https://www.lcsc.com/product-detail/C407516.html) ±1 %. With the 188–220 mV feedback given for 25 °C and above, and the initial tolerances, 33.12–39.54 mA is calculated. With [the Uniroyal 0603 temperature coefficient](../../docs/reference/uniroyal_thick_film_0603W.pdf), a 60 K change in the −200 ppm/K direction gives an upper case of 40.02 mA. Measure it without fail in the cold, with ageing and with driver drift. The manufacturer states that above 40 mA the life can be shortened. Here 40 mA is the project target for life. Between D401's reverse voltage rating and the upper point of the driver's open-LED protection there is only 1 V. Try the open circuit with a test load instead of the panel. Do not plug in the FPC before the voltage has decayed.

![Example of a supply transfer with 33 µF and 1.8 A](transfer.svg)

### Converter simulation

[The runs with TI's switching models](buck.txt) examine start-up, small and large load steps and load release on the same Core. [The TPS62130 model](https://www.ti.com/lit/zip/slvm436) is used unchanged. For [the TLV62569 model](https://www.ti.com/lit/zip/slvmbw3), the earlier tool's ngspice compatibility fix has removed an inverter that drove the same node a second time. The difference from the reference circuit, the droop correction factors and the assumptions are shown in the report. S1–S4 focus on the ESP's operating range. The PHY range is written separately. It must not be concluded that all thresholds are met at the same time.

| Scenario | Result and limits |
|---|---|
| [3V3 waveform](buck-3v3.png) | Three scenarios at converter inputs of 4.13 / 5.00 / 5.50 V. Corrected minimum with the +403 mA step for the C5: 3.282–3.283 V. On the 0.30 → 1.31 A step 3.251–3.254 V, on release 3.340–3.342 V |
| [HP converter](buck-vdd_hp.png) | 1.181–1.233 V on the +0.96 A step and on release. P4 Table 5-2 operating range 0.99–1.30 V. The effect of the chip's FB_DCDC trim during operation is not in the model |
| [TPS62130 reference](buck-sheet-tps.png) | 84.9 mV in the model instead of the 170 mV drop read from TI's graph. The correction factors of 2.00 and 1.55 used are estimates. The graphs show the raw simulation, the text the corrected results |
| [TLV62569 reference](buck-sheet.png) | Among the measures compared with the data sheet's examples, the largest difference is 29 %. It does not represent silicon tolerances |

In a pessimistic sensitivity calculation, subtracting a 51 mV droop and about 1.5 mV of copper drop at U7 from the lower static case of 3.211 V leaves 3.159 V. The margin to the PHY's lower limit is then about 24 mV. At the upper end, 3.412 V + 40 mV gives about 3.452 V, leaving 13 mV to the upper limit. This calculation combines different conditions. **A measurement at U7's pins is required in both directions.** The separate capacitor sweep of 45 runs shows that this margin can be used up if the current shortfall lasts longer. While the SPICE runs were going on, only R409's value changed on the Core. Since the LED driver is represented in the U4/U13 models by a fixed load budget, their netlists were not affected.

## 4 · Field, heat and housing

[The openEMS results](em.txt) cover two local transitions on the Core. Up to 1 GHz, the highest differential reflection is −25.4 dB for DSI D1 and −23.2 dB for Ethernet TX. Up to 2.5 GHz, −18.5 and −17.2 dB respectively. [The DSI frequency table](dsi-d1-inner.csv) and [the Ethernet table](eth-tx-via.csv) contain differential transmission, common-mode conversion and delay. The solver warned of a small time step and of eight unused copper boxes. The solution is lossless and the terminations are ideal. The final copper cross-sections and vias were compared with the starting geometry. In the DSI cross-section, the difference of the assumed bottom mask polygon was less than 0.000001 mm². The last R409 change did not change the package or the copper. All cable, component, connector and antenna effects need field measurement.

| Heat model | Loss in the Core | PCB average / hottest spot | Panel | Rear / front face |
|---|---|---|---|---|
| [Example operation](thermal.txt) · [map](thermal.png) | 1.34 W | +27 / +30 °C | +19 °C | +15 / +18 °C |
| [Continuous high load](thermal-stress.txt) · [map](thermal-stress.png) | 2.65 W | +46 / +52 °C | +28 °C | +24 / +26 °C |

The table gives rises over room temperature. The maps' colours are scaled to their own internal air reference. A 0.25 mm mesh, still air in the closed body, 5 W/(m²·K) on each face, conducting copper and a simplified panel/body model were used. The panel was kept conservative in both cases with 40 mA and 0.84 W. The high scenario assumes a continuous loss of 0.90 W in the P4 and 0.75 W in the C5. In a 40 °C ambient, the +52 °C case means about 92 °C on the board. This gives no approval of an operating temperature. The chip junction temperature, the Dock blocking the air flow, and solar load are not included. [The separate per-part heat calculation](power.txt) belongs to different reference boards. Do not add these figures directly onto the map.

In the [STEP-based model](mechanical.txt), the Core's panel clearance is 0.50 mm, and 0.37 mm under the wide strip. Twelve Core parts and some missing models in the Dock were represented by approximate bodies. The earlier drawer overlapped the C101 below it by about 2.89 mm³. A 1.9 mm pocket was cut. With [the new drawer](../../mechanical/dock/maratus-rev-c-drawer.stl) and the current boards, no nominal overlap remains. Real solder, material shrinkage, screw heads, connector tolerance, the FPC fold and cable force must be tested separately.

## 5 · Eight-wire harness

Base board J3, seen from the top: number 1 at (24.2 · 21.0) mm, number 8 at (24.2 · 7.0) mm. The contact board coordinates below apply when facing the spring side. On the solder side the direction is mirrored. Use a PHR-8 housing and terminals that suit the wire cross-section. [JST PH](../../docs/reference/jst_ePH.pdf) gives its 2 A value for AWG24. [The BAT Wireless spring](../../docs/reference/batwireless_BWCD-L5.0W2.0H2.5.pdf) is rated 1.5 A. Cut the cable to length in the real housing, with its twist and strain relief.


| Base J3 → contact J1 | Function | Contact board X / Y (mm) | Spring → Core P1 | Ends |
|---|---|---|---|---|
| 1 → 1 | PATH_A | 32.5 / 6.45 | P201 → b1 | U2.6 → VIN |
| 2 → 2 | PATH_B | 29.5 / 6.45 | P202 → b2 | U3.6 → VIN |
| 3 → 3 | GND | 26.5 / 6.45 | P203 → b3 and GND plane | return |
| 4 → 4 | TX+ | 29.5 / 2.55 | P102 → a2 | RJ45.1 ↔ PHY.30 |
| 5 → 5 | TX− | 26.5 / 2.55 | P103 → a3 | RJ45.3 ↔ PHY.29 |
| 6 → 6 | GND | 23.5 / 2.55 | P104 → a4 and GND plane | return |
| 7 → 7 | RX+ | 20.5 / 2.55 | P105 → a5 | RJ45.4 ↔ PHY.27 |
| 8 → 8 | RX− | 17.5 / 2.55 | P106 → a6 | RJ45.6 ↔ PHY.26 |

- 1 and 2 join only at the Core's VIN. 3 and 6 are separate GND returns. Use a separate 100 Ω twisted pair for 4–5 and for 7–8. Keep the untwisted part at the connectors short.
- a1, a4, a7, a10, b3, b8 and b10 are GND. The 1 kΩ identity on P204 → b4 and the Core's 10 kΩ pull-up produce about 0.30 V. Identity, correct seating and power enable are checked separately.
- a8, a9, b5, b6, b7 and b9 are free. Do not carry the b9 accessory output into the Dock. Check that, before the contact is seated, the power pin cannot touch the neighbouring signal target.

## 6 · First power-up and order of measurements

For every test, keep the board serial number, component lot, firmware version, environment, source model, cable, plug orientation and measurement setup. Archive the worst waveform record, the reset reason and the traffic error counters together.

1. **Unpowered check.** Under the microscope, check the J1 guides, the orientation of U1/U4/U6, open pads and via fill, the J2 stencil, DNP and the parts on the back to be assembled by hand. For [Hirose FH34](../../docs/reference/hirose_fh34.pdf), the Core J2 body centre in the CPL is X 37.31 and Y −48.915 mm, angle 180°. Confirm the twenty 0.25 × 0.65 mm paste apertures. According to [the two-lane panel drawing](../../docs/reference/KD040WXFID017_2lane_mipi.pdf), panel pin = 21 − J2 pin is assumed. Before applying power, measure with an adapter the continuity J2.17 → panel 4 LEDA, J2.19 → panel 2 LEDK, J2.14 → panel 7 IOVCC. A reversed connection can damage the panel.
2. **Core without panel.** With a current-limited 5 V, record the traces of TP101 5V_SYS, TP102 3V3, TP201 HP, TP202 FLASH, TP203 PSRAM, TP204 MIPI and TP206 / TP301 EN against TP104. After the [P4](../../docs/reference/esp32-p4_datasheet_en.pdf) and [C5](../../docs/reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) supplies are stable, allow at least 50 µs for EN. The reset low time is at least 1 ms for the P4 and 50 µs for the C5. Examine the TP207 and TP208 strap levels at power-up and after programming.
3. **C5 and antenna.** Fit the approved dual-band antenna. Raise the clock rate step by step with [SDMMC slot 1](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html) and [C5 SDIO](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio). Watch the 2.4 and 5 GHz TX, RX, reconnection and SDIO CRC counters. Compare the cases with the housing closed and with the Dock attached.
4. **Dock on its own.** First try J3.1 and J3.2 with separate loads, without the Core. Run both Type-C orientations and the default, 1.5 A, 3 A, SDP, DCP, CDP and open D± cases. Measure the sequence of J1 VIN, C115 VSAFE, U5 output, U1.7, U4.4, U4.10 and PATH_EN. Without a current enable there must be no supply on the springs. Record overvoltage and reverse current with a live cable, fast re-plugging, low input and a source collapse.
5. **PHY and cable.** Per [IP101G R01 Table 14](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=58), while GPIO51 is low, the supplies must be stable for at least 11 ms and the 25 MHz X1 clock for 10 ms, and the reset must stay low for at least 10 ms. Strap set-up 10 µs, hold 2.63 ms. Leave at least 10 ms before the first management operation. Verify address 1 and 50 MHz at the GPIO50 input. Examine 10/100 Mbit/s, two-way traffic, different switches and cables, CRC and renegotiation.
6. **Display and sound.** After verifying the supplies and the reset sequence, start the DSI test patterns at low brightness. Measure the current through R409, the D401 reverse peak and the open-LED shutdown. Test the 40 mA life target in the cold and in the heat. With the buzzer at 4 kHz and 50 % duty, check the ripple on 5V_SYS and on the backlight.
7. **Heaviest simultaneous load.** With a short spring probe ground, watch C301/C302, the sides of U7.13 and U7.31, TP206 and TP301. First trigger below 3.135 V and above 3.465 V. Check the ESP pins separately against 3.0–3.6 V. Keep the full-bandwidth record and the band-limited ripple record apart. Match 5V_SYS, the two branch currents, the source selection and the reset reason in the same event. The filtered ADC on GPIO17 cannot see fast drops.
8. **Contact and two supplies.** In a current-limited setup, try slow seating, a single spring, a single GND, unbalanced resistance, the two plug-in orders of the sources and the two removal orders. If there is back-current into the host's VBUS, an EN pulse, partial power-up, repeated start-ups or damage, stop the design. Aim for a safe shutdown on a contact fault, and uninterrupted, error-free operation on a sound plug-in.
9. **Heat and EMC.** In the highest target ambient, with the housing closed, run it on the Dock and on its own until it is thermally stable. Measure U1, U2, U4, U6, U7, U8, U13, the inductors, the contacts, the panel and the accessible surfaces. Compare the component limits for the package and revision concerned. Plan ESD tests for USB, RJ45, the springs and the key, and Ethernet common-mode, switching harmonics and radio pre-compliance tests.

### Evaluating oscilloscope records

[The measurement tool](../../tools/revc_scope.py) expects a CSV that holds only steady operation, trimmed of start-up and shutdown. The first line must hold `time_s` together with one or more of the recorded channels. The accepted voltage names are `p4_v`, `c5_v`, `phy13_v`, `phy31_v`, `dock_vin_v` and `vsafe_v`. Time is in seconds, voltage in volts, the decimal mark is a point and the column separator a comma. The channel names stand directly for the supply pin of the part concerned.

```sh
python3 tools/revc_scope.py record.csv
```

For each channel, the lowest and highest value are written, together with the number of samples out of limits, the number of adjacent sample groups and the longest observed duration. If there is a sample out of limits, the exit code is 1. For a single sample the duration is written as zero; shorter pulses can be missed. Verify the real reset decision with EN and the event log. For VSAFE the lower limit is only the U5 input limit. Measure the TPS2553 and the 3V3 regulation separately. [The tool's test](scope-selftest.txt) was done with synthetic data.

## Production and reproduction

[Production documents and commands](../../README.md) · [Sourcing observation of seven critical parts](sourcing.csv) · [Local source documents](../../docs/reference)

The status on the JLCPCB product page does not mean a stock quantity or a reservation. It must be queried again, U6 [TPS259531DSGR](https://jlcpcb.com/partdetail/TexasInstruments-TPS259531DSGR/C2155674) included, with the exact BOM quantity and delivery. The Gerber, drill, CPL, mask and paste files are previews. Ask the manufacturer for DFM on the hand assembly of the bottom side, the spring jig, the U6 EP solder, the USB-C locating holes and the via-in-pad process. In this review the fast digital processing was run all together, and the heavy analyses one by one with their own commands. Compare [the PCB file hashes](boards.sha256) from the repository root with `sha256sum -c reports/rev-c/boards.sha256`.

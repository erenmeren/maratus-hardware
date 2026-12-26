# Maratus Rev B • Independent hardware review

**21 December 2026 · Base version 5c089de · Prototype candidate**

I do not give approval for series production. The schematics, copper and assembly data of the three boards agree with each other. Before the first order, the clearance of the USB-C guide holes, the via fill process, the stack-up and the stencil must be confirmed with the manufacturer. On the first prototypes, the supply transfer, the real panel tail, the contact order and the Ethernet cable have the highest priority.

**Use decision** — In the Dock, Ethernet carries data. The supply comes from a USB-C source that advertises 3 A at 5 V. The Core can also be supplied from its own USB-C port. With two power sources plugged in, U6 selects between them. Uninterrupted operation while the cable is unplugged and plugged in has not been proven yet.

## Design and verification

| Board | Layers and thickness | Pins compared in schematic and PCB | Independent function table | Automatic assembly | Hand assembly rows | Not fitted |
|---|---|---:|---:|---:|---:|---:|
| [Core](../../hardware/core/maratus-core.kicad_pro) | 8 layers, 1.2 mm | 815 | 404 | 219 | 3 | 3 |
| [Dock base board](../../hardware/dock-base/maratus-dock-base.kicad_pro) | 4 layers, 1.6 mm | 121 | 85 | 21 | 6 | 0 |
| [Contact board](../../hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 layers, 1.2 mm | 30 | 28 | 0 | 16 | 6 |

The thickness is the total of the finished board. On the Core, P1 stands for 20 separate targets in one row; on the contact board, J1 stands for the cable harness. The [assembly list](assembly.csv) leaves out the test pads and the mounting holes. Retail stock, the risk of counterfeit parts, the fit of equivalents and the placement machine's zero angles must be checked separately.

With KiCad 10.0.9, the enabled checks give on all three boards **0 ERC findings, 0 DRC findings, 0 unconnected items, 0 schematic/PCB mismatches**. The DRC exception lists are empty. The categories KiCad does not run, the counts and the track lengths are in the [check output](checks.txt). For example, the missing-courtyard check is off. The nets of the 966 pins in the schematic XML were compared with the numbered board pads. The two fixing pads of BZ701, which have no electrical function, were checked separately for being unconnected. Pins with more than one physical pad were counted once.

[The function and expected connection of 517 pins](../../hardware/inputs/rev-b-pin-functions.csv) were defined separately from the manufacturers' tables and from the product's connection intent. Between the boards, the physical contact map, the separation of NC pins, critical passives and DNP states were also checked. This scope does not mean that every electrical limit or every passive was independently confirmed. Old calculations, Excel thresholds and the test results of the 6-layer version were not used as acceptance criteria.

## Dock and power path

There is no PoE power-receiving circuit in the [Würth 7499010121A connection diagram](https://www.we-online.com/components/products/datasheet/7499010121A.pdf#page=2) or on the present 46.2 × 25 mm base board. Direct PoE needs access to the required terminals on the cable side, compatible magnetics, PD detection and classification, isolation, a converter, and thermal and mechanical design. To keep the present housing, I chose a separate USB-C supply. If a single long Ethernet cable is needed, a suitable active PoE+ splitter can be used outside the Dock. Together with the RJ45 data output, its **regulated 5 V and 3 A advertisement over CC** must be verified under load. A 5 V/3 A marking on it alone is not enough. Do not apply passive PoE voltage to the board.

In line with [STUSB4500L DS13102, Table 4 and Figure 9](https://www.st.com/resource/en/datasheet/stusb4500l.pdf), U1's CC1DB and CC2DB pins are connected to their CC lines. VSYS is at ground. In the factory setting, VBUS_EN_SNK turns Q1 on. When RP_3A is active, the two [TPS2552](https://www.ti.com/lit/ds/symlink/tps2552.pdf) are enabled. With default USB current or a 1.5 A advertisement, the Dock's power outputs must stay off. Do not count a USB-A adapter or a computer port as a 3 A source. The Dock's USB-C carries no data.

R107/R108 are 20 kΩ. TI's table for 20 kΩ gives a continuous current-limit threshold of 1.20–1.375 A per channel. The [BAT Wireless pin](../../docs/reference/batwireless_BWCD-L5.0W2.0H2.5.pdf) has a rated current of 1.5 A. Resistor tolerance, the first-contact surge, contamination, unequal current sharing and heating during current limiting must be measured separately. It was not assumed that a single contact carries the full load. Because the two channels work into a common load, confirm parallel use and reverse-current behaviour with the manufacturer. Use two GND wires. The 2 A value in the [JST PH catalogue](../../docs/reference/jst_ePH.pdf) is for AWG24.

### Eight-wire cable

Seen from above, J3's number 1 is at board coordinate (24.2, 21.0) mm and number 8 at (24.2, 7.0) mm. On the contact board, the positions below refer to the **top view of the spring side**. Seen from the solder side, right and left swap. Follow the numbers printed on the bottom side. A PHR-8 housing and eight crimp terminals that suit the wire cross-section are needed. Set the final length and the bending allowance in the housing.

| Base J3 → contact J1 | Function | Contact board X / Y (mm) | Spring → Core P1 | End |
|---|---|---|---|---|
| 1 → 1 | PATH_A | 32.5 / 6.45 | P201 → b1 | U2.6 → VIN |
| 2 → 2 | PATH_B | 29.5 / 6.45 | P202 → b2 | U3.6 → VIN |
| 3 → 3 | GND | 26.5 / 6.45 | P203 → b3 and GND plane | return |
| 4 → 4 | TX+ | 29.5 / 2.55 | P102 → a2 | RJ45.1 ↔ PHY.30 |
| 5 → 5 | TX− | 26.5 / 2.55 | P103 → a3 | RJ45.3 ↔ PHY.29 |
| 6 → 6 | GND | 23.5 / 2.55 | P104 → a4 and GND plane | return |
| 7 → 7 | RX+ | 20.5 / 2.55 | P105 → a5 | RJ45.4 ↔ PHY.27 |
| 8 → 8 | RX− | 17.5 / 2.55 | P106 → a6 | RJ45.6 ↔ PHY.26 |

- 1 and 2 join only in the Core's VIN copper. With the Core detached, do not bridge the two lines. 4–5 and 7–8 must be separate 100 Ω twisted pairs. Keep the exposed wire length short and add strain relief to the cable.
- a1, a4, a7, a10, b3, b8, b10 are GND. On P204 → b4, R101 1 kΩ and the Core's R601 10 kΩ form an identity of about 0.30 V. Calibrate the GPIO16 ADC with real samples.
- a8, a9, b5, b6, b7, b9 are unused. b9 in particular is an accessory output. Do not carry USB or the accessory supply to the Dock. If the centre shifts, voltage can reach a signal pin. On a current-limited set-up, check that the guide aligns before contact, the sideways shift, and the case where only one supply or only one GND is left during removal.

## Critical corrections in the Core

- The [ESP32-P4 v3.x pin table](https://documentation.espressif.com/esp32-p4_datasheet_en.pdf) and the [schematic guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/schematic-checklist-esp32p4.html) were taken as the basis. U1.101 and U1.102 were defined as supply inputs. TPS62130 U13.4 PG is left open. The CSI and DSI REXT resistors R217 and R216, 4.02 kΩ, are fitted. The decoupling capacitors and the tracks at the P4 and C5 supply inputs were rearranged. For the C5, C301 and C302 were moved closer to the module's supply pin.
- Core J1 has two 5.1 kΩ Rd, CC protection and a 1 µF input on VBUS. The large capacitances are at U6's output. C102 and C118 sit on the VIN path. The leakage current of the 5 V TVS diodes at 5.5 V and their temperature must be measured. While there is supply from the Dock, [TPS3700](https://www.ti.com/lit/ds/symlink/tps3700.pdf) and [TS3USB31E](https://www.ti.com/lit/ds/symlink/ts3usb31e.pdf) separate the service port's D± lines according to VBUS. [CC protection](https://www.ti.com/lit/ds/symlink/tpd2e2u06.pdf) is on both boards. The Core's own USB-C input has no hardware 3 A lock like the Dock's. Read the CC1/2 dividers with GPIO18/19, and do not exceed the allowed current when starting from a computer. No USB compliance test was done.
- [TPS2121](https://www.ti.com/lit/ds/symlink/tps2121.pdf) U6: IN1 is the Dock, IN2 the Core's USB-C. With 3V3 active, the nominal takeover is at 4.604 V and the release at 3.995 V. For R115 44.2 kΩ, TI's threshold is 2/2.5/3 A. **A 3 A source label does not mean that the device can draw 3 A continuously.** With the new OV dividers, the rising threshold is 5.573–6.094 V and the falling one 5.463–6.039 V. After an overvoltage, a source that comes back to 5.5 V may not recover at every tolerance corner. A high ST level alone does not count as proof of the Dock.
- The feedback of [TPS62130](https://www.ti.com/lit/ds/symlink/tps62130.pdf) U13 is 31.6 kΩ and 10.1 kΩ, both 0.1 %. Under the data sheet's conditions, PWM gives 3.235–3.371 V and PSM 3.219–3.404 V. Track loss, transitions, DC bias and the real output capacitances must be measured. [TLV803E](https://www.ti.com/lit/ds/symlink/tlv803e.pdf) U10/U16 give separate open-drain resets. The falling threshold is 3.018–3.142 V. It does not protect the PHY's lower limit of 3.135 V in all conditions. Hold the PHY reset over GPIO51 until the supply is stable.

## Signal and fabrication limits

Nominally, JLC08121H-3313 was chosen for the Core and JLC04161H-3313 for the Dock. The Core's order is F, GND, fast signals, GND, 3V3/VDD_HP, 3V3, GND, B. The layers also carry short local connections and cut-outs. The main gain of choosing eight layers is a close GND reference for RMII on the bottom side and an inner signal layer that lies between two GND planes. Power selection, pin arrangement and FPC orientation are separate design topics.

The [finite-difference calculation](../../tools/revb_impedance.py) solves the correct track cross-sections with 5 and 2.5 µm meshes. Dielectric thickness ±10 %, Dk ±5 % and width ±10 µm are simultaneous stress cases. They are not a tolerance commitment by a manufacturer. [All results](impedance.txt) are for a straight cross-section. Discontinuities from pads, vias, connectors, cables, neighbouring copper, the glass weave and the return current are not in the model.

| Cross-section | Width / gap mm | Nominal Ω | Stress cases Ω |
|---|---|---:|---:|
| USB outer | 0.1356 / 0.1502 | 93.75 | 84.29–102.94 |
| SDIO outer | 0.1509 | 51.87 | 46.24–57.47 |
| SDIO In2 | 0.108 | 49.71 | 43.91–55.51 |
| DSI and Ethernet In2 | 0.100 / 0.208 | 97.05 | 86.41–107.49 |
| RMII outer | 0.152 | 51.69 | 46.08–57.27 |
| RMII narrow exit | 0.100 | 61.96 | 55.21–68.65 |
| Dock Ethernet outer | 0.136 / 0.164 | 95.11 | 85.52–104.44 |

Per the [Espressif layout guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html), aim for ±10 % on USB 90 Ω, MIPI 100 Ω and SDIO 50 Ω. Some stress cases fall outside. Settle the real stack-up, the controlled-impedance cross-sections and the coupon/TDR results with the manufacturer. A general KiCad class cannot be applied the same way to every layer. In particular, the SDIO inner and outer widths differ.

- The six DSI copper tracks are 39.6765–39.6774 mm. The D1 pair stays on the top side longer than the others. Because of different layer speeds and transitions, geometric matching alone is no proof of timing. The SDIO totals are 36.414–37.696 mm, CLK 36.962 mm. The largest difference to CLK is 0.734 mm. 50 mil corresponds to 1.27 mm. The figures include the branches.
- The USB-C copper totals are 54.9077 and 54.9079 mm. Three duplicated D+ lines were removed. Test the real signal path in both plug orientations. The in-pair differences of Ethernet TX and RX are below 0.001 mm on each board. Impedance discontinuities in the spring contacts, the wires and the connectors are not included.
- **Open layout deviation** — For P4 pin 75 VDD_LDO and 77 VDD_DCDCC, the recommended width is 20 mil, 0.508 mm. The first exits from the 0.35 mm pitch package are 0.254 mm. The copper widens further on. The main HP distribution is on an inner plane. The exit of 54 was widened and 76 got an extra via. Do not count the short necks as full 20 mil compliance. Measurements of voltage droop, ripple and heating near the P4 are needed.
- For [JLCPCB's fabrication limits](https://jlcpcb.com/capabilities/pcb-capabilities), a [second scan](dfm.txt) separate from the project rules was run. Via hole–copper 0.20 mm, PTH hole–copper on inner layers 0.30 mm, PTH hole–track 0.28 mm. 27 tight vias are 0.38/0.20 mm, with a remaining annular ring of 0.09 mm. On the Core and the Dock, the closest distance from the J1 GND pads to the fixing holes is 0.1944 mm. An extra scan that applies 0.20 mm to all holes gives four warnings per board. They are between NPTH and pad. CAM approval must be requested with the [GCT drawing](../../docs/reference/GCT_USB4105_drawing.pdf) kept as it is.
- On the Core 181 via centres and on the Dock base board 54 lie in an SMD pad area. Ask for **resin-filled, copper-capped via-in-pad (POFV)** and a stencil review. Under [JLCPCB's process information](https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv), confirm the option separately for the 4-layer base board. Because the contact board is 38 × 9 mm, decide on panelisation, the separation allowance and the soldering fixture.

## Power transfer and heat

[The calculations and 27 ngspice runs](power.txt) are for exploring the application limits. C104, C105 and C108 total 66 µF nominal. Measure the effective value with voltage, temperature and ageing. The scenario used a start of 4.60 V, ESR 20 mΩ, a source resistance of 100 mΩ and a constant-current load. I compared the **5 µs typical** time that TI gives for fast transfer with interruption cases of 10 and 20 µs. A simple model in which the source is cut off completely was used. The real U6 control loop, contact bounce, cable inductance, the readiness of the other source and the converters' constant-power behaviour are not included.

![Supply transfer for 33 µF effective capacitance and 1.8 A](transfer.svg)

At 33 µF and 1.8 A, the lowest 5V_SYS is 4.291 / 4.019 / 3.473 V respectively. At 22 µF and 20 µs it is 2.928 V. U13 can lose its 3.3 V regulation and the system can restart. Test while plugging and unplugging the active source. There is no battery that gives uninterrupted operation when there is no second source.

Assuming a 5 V source, a common 150 mΩ, an extra 50 mΩ of cable/contact resistance per channel, equal sharing, a 135 mΩ switch per channel and a 100 mΩ mux, 5V_SYS is about 4.38 V with a 1.8 A load. The real resistances must be measured at high current. During current limiting, the I²R estimate does not hold for the pass elements.

| Case | Loss | Rise above ambient |
|---|---:|---:|
| TPS2121, 1.8 A, 100 mΩ | 0.324 W | 23.5 °C |
| One TPS2552, 1.375 A, 135 mΩ | 0.255 W | 46.6 °C |
| 3V3 buck, 2 A and an assumed 90 % efficiency | 0.733 W | 33.0 °C |
| Backlight, 18.6 V × 40 mA and an assumed 85 % efficiency | 0.131 W | 34.6 °C |

These are first-order estimates from the RθJA in TI's data sheets, on separate reference boards. For the buck and the boost, they are cautious cases that put the whole conversion loss on the IC. The closed body and the mutual effect of the P4, C5, PHY, panel and neighbouring parts were not taken into account. The real junction temperature or a temperature map of the whole board cannot be derived from these figures.

## Assembly, firmware and first start-up order

1. **Before applying power**, check under magnification the orientation of J1 and J2, pin 1, the ESD arrays, U6, U13, U14, Q1, the inductors and the bottom-side assembly. For the [Hirose FH34](../../docs/reference/hirose_fh34.pdf), J2's 20 paste openings are 0.25 × 0.65 mm. The centre of the part body in the CPL is X 37.31 and Y −48.915 mm. Confirm the 180° rotation on the pick-and-place screen. For [Startek V1.2](../../docs/reference/KD040WXFID017_spec_v1.2.pdf) and the [two-lane connection](../../docs/reference/KD040WXFID017_2lane_mipi.pdf), panel pin = 21 − J2 pin was assumed. With an adapter, measure the continuity J2.17 → panel 4 LEDA, J2.19 → panel 2 LEDK and J2.14 → panel 7 IOVCC. LEDA reaching DSI can damage the panel.
2. For the **Core without the panel fitted**, use a current-limited 5 V source. Against TP104 GND, record the traces of TP101 5V_SYS, TP102 3V3, TP201 VDD_HP, TP202 VDD_FLASH and TP203 VDD_PSRAM. Examine the reset sequence with TP206 P4_EN and TP301 C5_EN. In line with the [P4 data sheet](https://documentation.espressif.com/esp32-p4_datasheet_en.pdf) and [C5 module §4](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf#page=18), wait at least 50 µs after the supply is stable. The reset low time is at least 1 ms for the P4 and at least 50 µs for the C5. For download, reset TP206 while TP207 is low and TP208 is high. In normal operation TP207 is PHY TXD1, so the fixture must release it.
3. For **P4–C5**, use [SDMMC slot 1 and the GPIO matrix](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html). CLK/CMD/D0/D1/D2/D3 are GPIO42/41/43/44/39/40 respectively. 3.3 V, four bits. R302–307 are 0 Ω; per the [C5 SDIO guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio), the six lines have 51 kΩ. R313 and R316 are fitted, R314 and R315 are not fitted. C5 GPIO25 high, MTDI low: sampling on the rising edge and driving on the falling edge. GPIO45 C5_EN must be driven by open drain only. In a normal start-up, GPIO46 C5_BOOT must stay high. Connect the external antenna to ANT1. Under Wi-Fi traffic, record the SDIO error counters in both directions.
4. For the **panel**, set LDO3 to 2.5 V and confirm it at TP204. Once IOVCC 1.8 V and 3.3 V are stable, give a RESET pulse with GPIO3. After DSI has started, switch the backlight on with GPIO2. With [TPS61169](https://www.ti.com/lit/ds/symlink/tps61169.pdf#page=5) and R409 5.1 Ω ±1 %, 36.50–43.57 mA was calculated at full duty at 25 °C and above. The panel document gives 40 mA typical and leaves the maximum open. In the first verification, start from low brightness. Verify the temporary 90 % firmware limit by measurement. The PWM percentage alone does not guarantee the current. For the buzzer, use short pulses at 4 kHz and 50 % duty.
5. With the **Dock alone**, measure J3.1 and J3.2 with a 3 A advertisement, a 1.5 A advertisement, default current, both plug orientations and unpowered. Test each channel with its own electronic load. Watch U1.16, U1.20 and the output of Q1 together. Then, with the Core connected, record the currents through the two channels separately. With a single contact, slow seating and separation, check reverse current, heating and reset.
6. For **Ethernet**, the preliminary version of [IC Plus IP101G R01 Table 14](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=58) was taken as the basis. Confirm the current IP101GRI revision with the supplier. Keep the reset low with GPIO51. Meet these conditions together: supplies ready for at least 11 ms, 25 MHz X1 valid for at least 10 ms and reset low for at least 10 ms. Keep GPIO28 an input during reset. Strap set-up 10 µs, hold 2.63 ms. After reset, leave a 10 ms wait before the first MDIO operation. The PHY address is 1. MDC GPIO31, MDIO GPIO52. At the start, MDC at most 2.5 MHz. R506 is fitted and R508 is not fitted. On GPIO50, use the 50 MHz clock from the PHY as an input. 3.135–3.465 V at U7.13 and U7.31, 10/100 link, packet errors, renegotiation and two-way traffic must be checked.
7. Under **simultaneous load**, the Core USB-C, the Dock USB-C and both together must be tried. Watch VBUS, VIN, TP101, TP102 and EN. Remove the two sources one after the other. The USB data line must connect only while a valid VBUS is present. Check reverse current into the host port and the brownout records. With the housing closed, in the highest target ambient, with panel, Wi-Fi, Ethernet and buzzer, record until the temperature is stable. Stop the test if a current limit, a reset, a transmission error or a part's operating limit is exceeded. After that, test EMC, ESD, RF and the cable's plug/unplug life.

The [mechanical results](mechanical.txt) show no model collision. There is 0.50 mm nominal between the panel and the tallest part, and 0.37 mm under the wide tail. On the Core, 12 approximate boxes were used for missing models. On the Dock, the RJ45 and the mating PH cable were represented by boxes. The STUSB4500L's model, the wire routing, contact flex, adhesive, bending and manufacturing tolerances are not fully represented. The 0.9 mm compression for the 14 springs is a design assumption. No decision on series tooling should be made before the guide, the holding force and the contact resistance have been seen with real parts.

## Reproduction

At the repository root, `tools/check_all.sh` reproduces the connection, second fabrication scan, power and impedance results. `tools/revb_step.sh` updates the STEP outputs and runs the mechanical checks. [Set-up and file paths](../../README.md) are in the root document. The fabrication previews are under `out/fab/rev-b/`, the ngspice circuits and sample waveforms under `out/revb/power/`. The contact board has no automatic assembly. An empty CPL file is expected. In this package, no order, manufacturer approval, firmware upload or bench measurement was made.

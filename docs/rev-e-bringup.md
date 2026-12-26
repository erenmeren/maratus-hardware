# Maratus Rev E · Acceptance plan for the prototype

Core version E5, Dock base board and contact board version E8.

No box of this plan has been completed physically. Record for every test the board's serial number and chip markings, the [PCB hash](../reports/rev-e/boards.sha256), the firmware version, the load used, the source, the cable, the ambient temperature, the instrument, the probe, the bandwidth and the raw trace. Stop applying power outside the limits. Schematic, soldering and supply problems have to be solved first.

## 1. Before fabrication, and assembly without power

- [ ] Have the factory check the [assembly](../reports/rev-e/assembly.csv), the [pad report](../reports/rev-e/factory.txt), the [exceptions](layout-brief.md), the [fabrication instructions](../reports/rev-e/FABRICATION.md), the factory's real stack-up and the final Gerbers together. Get a written CAM result for the order of layers, dielectric thickness, finished copper, impedance coupon, planar filled and copper-capped vias, 0.20 mm pads, mask bridges, 0201 placement and stencil.
- [ ] Verify the markings of U1 P4NRW32X and U2 C5-WROOM-1U-N8R8, that the P4 is v3.x, the panel variant and the real orientation of J2's latch. R314/R315/R508 are empty. Verify that `maratus-core-F_Paste.gtp` in the E5 Gerber archive has no opening at these three places of the Core's stencil. On the Core's back SW701, D703 and the socket P1 are fitted by hand. Check the 35 machine placements on the front of the Dock base board, above all U8, U9, U10, D1, R120 and R121, and the 18 placements on the contact board, above all U1, U2, U3, TH101 and the plus end of C104. J2 and J3 are fitted by hand. Verify the marking or the reel label of R103 RV1206FR-071ML, of the Core's R709 TNPW04023K92BEED (3.92 kΩ, 0.1 %, 25 ppm/K, 0402) and of L401 LPS4018-472MRC.
- [ ] The Core has to be E5, the Dock base board and the contact board E8. Read what is printed on the boards. Try the boards and the shell without power. The 24 pins have to pass through the holes of the shell without rubbing. Turned round, the Core must not fit. Do not use force. Measure the force to plug and unplug the Core; the socket's data sheet does not give it. While plugging, the board rests on the USB-C shell: examine J1's solder joints after 50 cycles. Check that the M4 brass insert does not crack the body, that the screw seats the 24 pins fully, and the polarity of the magnets.
- [ ] With the cover closed pull the USB-C cable from outside. The cable tie has to take the load and the plug must not move. The plug does not fit if its body is longer than 25.5 mm or the cable thicker than 4.5 mm. Try that the LAN plug stays in the opening and comes out with a finger nail. Press the key through the key hole with a finger.
- [ ] With the cable and the contact board separated from the Core, trace both supply ends one by one. 5 V may reach only the header's pins b1 and b2. a5, b11 and b12 go only to the light line's driver, switch and heat cut-off, b9 only to the temperature sensor, and without the Core they must carry no voltage. b3–b8, b10, a9 and a10 are not connected in the Dock. Test the common GND and the insulation before you feed both branches.
- [ ] Check with X-ray/AOI the wetting, solder bridges and solder drawn into vias under the P4's split EP, U6, U7, U13, the ESD arrays and the Dock's U8/U9/U10. Take dimensions from a sample for J1's shell and its locating holes, both USB-C connectors, J2, the socket, the header, the cable and the covers.
- [ ] Check that there is no lasting short circuit between GND and 5V_SYS, 3V3, PHY_3V3, VDD_HP, VDD_FLASH, VDD_PSRAM, VDD_MIPI, VBUS_9V, 5V_DOCK, 5V_LED, LED_5V and LED_A. Take the effect of protection diodes and capacitors in the circuit into account. U17.3 → 3V3.
- [ ] With the panel without power match [all 20 lines](../reports/rev-e/fpc.txt). Seen from the front panel 20 → J2.1, panel 1 → J2.20. The assumption of two folds and assembly without a twist has to agree with the real contact side. Panel 4/2 → LED_A/K. Do not unplug the cable under power. Check the voltage on C404 and LED_A and wait until it has discharged.
- [ ] On the Dock's J3 and the contact board's J1 find the order below with a continuity measurement, starting from the marked pin number 1. Numbers 3 and 4 are joined on the base board (5V_DOCK) and separate on the contact board. Number 1 is the LEDs' 5 V. The cable has to be straight, number 1 to number 1. Ready-made cables are also sold in reversed order: measure both ends. Between ACC_ID and GND there is 1 kΩ.

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| J3 → J1 | 5V_LED | GND | PATH_A | PATH_B | GND | TX+ | TX− | GND | RX+ | RX− |

## 2. Power-up, one supply at a time

- [ ] Use a current-limited 5 V source, a suitable USB-C source controller and a current measurement. At first keep the panel, the Dock and the accessory disconnected, the light off and the resets low. After the search for short circuits raise the loads in steps. Tell a dip caused by the current limit from a fault of the charger or the board. Apply no voltage other than 5 V to the Core's own USB-C and no passive PoE anywhere.
- [ ] On the Core TP101 is 5V_SYS, TP102 the main 3V3, TP103 V_ACC, TP104 GND. Measure with a short ground spring or a differential probe and use the return of the same part. Compare TP102 at the same time with the 3V3 at U2.2 and near U1. Measure U17's input at C509 and its output with the pair TP501 and TP502. Compare with C510, C220/C232 and U7.13/31.
- [ ] TP201 and C249 are VDD_HP, TP202 VDD_FLASH, TP203 VDD_PSRAM, TP204 VDD_MIPI. Measure the FLASH also at the supply pins of the [W25Q128JV](reference/W25Q128JV_RevF_03272018.pdf). Record the phase of operation for the P4's dynamic HP setting and the MIPI LDO that the firmware turns on. The [P4's table 5-2 and start-up timing](reference/esp32-p4_datasheet_en.pdf) apply.
- [ ] Run the flash read together with PSRAM and DSI load. On the same trigger record the minimum, the maximum, the ringing and the recovery time at C222.1 near U1.71, at C209.1 near U1.30 and at the external flash U3.8, each against its local GND. The [DC model](../reports/rev-e/flash.txt) does not cover transient dips and ringing.
- [ ] Turn on SDIO and the C5's transmission under the same load. Check the 3V3 at C247.1 and C248.1 and the voltage at C230.1 near U1.85 with probes on short ground connections. Record VDD_HP at C249.1. Repeat the checks of RMII_TXD1's setup, hold and levels with R214 in its new place.
- [ ] TP206 is P4_EN, TP207 GPIO35, TP208 GPIO36, TP209/210 UART0. Leave GPIO35 free at a normal start. For programming GPIO35 has to be low and GPIO36 high. After the strap hold time disconnect the adapter before you turn on Ethernet. Do the USB enumeration in both orientations, the ROM log, the chip revision, and stress tests of the flash and of the PSRAM when hot.
- [ ] TP301 is C5_EN, TP302 C5_BOOT, TP303/304 UART, TP305/306 GPIO27/26 and TP307 WAKE. The P4's GPIO45 is open drain only. Verify the SDIO sampling edge with the C5's GPIO25 high and MTDI low. Do not start RF transmission before a suitable external antenna is connected. Check that the [C5 module](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) and the [change notice](reference/espressif_PCN20251201_C5.pdf) agree with the delivered product.
- [ ] **Measure R120 before the base board is connected to a charger: 6.04 kΩ between U8.8 and GND.** If it is open, U8 asks for 20 V. Make the first try with a source of limited voltage: with 5 V on J1, U9 and U10 have to stay off; while the voltage rises, 5V_DOCK and 5V_LED have to turn on at 7.94 V at the latest; while it falls, they have to turn off before it is down to 6.2 V. Both are 4.92–5.26 V. Then measure with an artificial load at 0.5–1–1.7 A on 5V_DOCK, at 0.5–1–1.2 A on 5V_LED, and then with both together: J1, the outputs, the ripple, the charger's current (below 2 A) and the temperature of U9, U10, L1 and L2.
- [ ] Try at least three different USB-C PD chargers (18, 20 and 30 W or more), a 5 V/3 A charger without 9 V, a computer's port, BC1.2 and an A–C cable, in both plug orientations. The Dock may start only on a source that gives 9 V, and J1 must not exceed 9.45 V on any source. At the moment of plugging about 23 µF hang on J1, while USB Type-C allows 10 µF before the contract: record whether a charger turns off and on. With slow plugging, unplugging under load and fast replugging record the peaks of J1 and 5V_DOCK, the start with the Core plugged in and the load steps.

### Service port and RJ45

- [ ] Feed the Core from the Dock. In a current-limited USB test set-up sweep J1's VBUS 0→5→0 V. Do not apply external VBUS to a computer. Watch J1 VBUS, U14.1 OE, D+, TP501/502 and 5V_SYS. By the [static model](../reports/rev-e/revision.txt) OE has to go low at 3.581–3.668 V rising and high at 3.500–3.631 V falling, at the start of life. Compare hot and cold measurements with the matching tolerance row. Include the uncertainty of the measurement. Connecting has to happen within 0.8–4.0 V, disconnecting without exceeding 3.67 V and above the highest PHY_3V3. At the upper limit for disconnecting the calculated margin is only 22 mV.
- [ ] With the Dock on, unplug J1 suddenly. Record the reverse current, VBUS discharging and OE going high. The switch must not latch through the D+ pull-up, and there must be no reconnection and no back-feed into the host. Verify the USB connection time in the state in question, 1 s at most, and the transition of the 5 V Type-C sink to disconnected below the threshold, 40 ms at most, separately. The edge of OE alone does not meet these tests.
- [ ] Then try enumeration, download, resume from suspend, replugging and source transfers in both cable orientations with the Dock and with J1 alone. Do not exceed the permitted current. Test the full load only on a data port that gives enough current. In the example of a 4.75 V source and a 0.25 Ω cable about 4.42 V are expected at J1. If the service breaks off, examine VBUS, U6's selection, 5V_SYS and 3V3 at the same time.
- [ ] Confirm the path of R103 and C105 between CHASSIS and GND without power. Run a long Ethernet load over a real cable. In a competent laboratory record the Ethernet error counters, resets, the USB connection and permanent damage during the ESD test on the RJ45's shell.

### Light line

- [ ] Without power check on the contact board the continuity of J2.3 to GND, J2.1 to U2.6, U1.3 to P1.b11, U1.1 to P1.a5 and U3.6 to U2.3; that there are 10 kΩ between U2.3 and P1.b12 and 100 kΩ between P1.b9 and TH101; and that J2's pins are not shorted to one another. Trace the cable's three wires one by one to the strip's 5 V, DIN and GND. The colours of ready-made cables are not a standard. A reversed supply destroys the LEDs.
- [ ] With no strip connected turn GPIO13 on. Measure the 5 V at J2.1, the 0–5 V data at J2.2, and the voltage left on both while the light is off. Load J2.1 with 0.5 and 1.0 A. With a current-limited source short J2.1 to GND: U2 has to limit at 1.02–1.21 A, and 5V_DOCK, 5V_SYS and 3V3 must not be affected.
- [ ] Connect the strip. Measure the inrush current, the current with the LEDs dark, the average and peak current with one colour, the rainbow and white, the pulse frequency and the ripple on C104. Use this measurement to set the fixed level of white to an average of 1.0 A. Record the lowest value of 5V_SYS during full sound and Wi-Fi transmission. The LED data must show no errors and no flicker.
- [ ] Check that the ring sits in its channel, that its lip does not lift the Core and that the 24 pins go in fully. Look whether single LEDs can be made out and how the ring looks when it is dark. The Core must not rest on the ring; its back has to sit on the shell.
- [ ] Compare Wi-Fi range and packet loss on both bands with no strip, with the strip connected and dark, and with the strip lit. **Heat:** measure the temperature of the strip, the ring, the outside of the shell and the Core while the rainbow and white are lit at full level for at least 2 hours. The calculation expects the strip 38–50 °C above the room. The shell must not soften; the limit of the surface that is touched has to be set by a competent laboratory. Do the ESD test on the ring there too. J2 has no ESD protection of its own.

- [ ] **Heat cut-off.** At room temperature compare the voltage at P1.b9 with a calibrated thermometer (1500 mV at 25 °C). While the light is on, warm TH101 slowly with hot air: U3 has to cut the light between 78 and 84 °C and release it about 1 °C lower. Repeat the same test with the P4 not in reset but with the heat task stopped. Verify that the firmware turns the light off with TH101 shorted and with TH101 open.
- [ ] **Hot room.** Run the Core alone and in the Dock in a chamber at 50 °C, in normal use, for at least 4 hours. Record the moment the light goes off and the screen goes down to 40 %, the moment both come back after the chamber has returned to 25 °C, and meanwhile the temperatures of the processor, the C5, TH101, the strip, the RJ45, the panel and the glass. The light must not go on and off more than once per hour. Make the same measurement with the thermal pad and without it.

### Speaker

- [ ] Check LS701's four solder joints and that it lies flat. Without power measure about 8 Ω between pins 1 and 2. Its height over the board must not exceed 4.2 mm, and it must not touch the panel's tail.
- [ ] While GPIO6 is low measure U19's supply and outputs. Then begin with 1 kHz at −20 dB. At −6 dB and 0 dB record the average and the peak of the 5V_SYS current and the dips of 5V_SYS and 3V3. The peak must not exceed 0.15 A at −6 dB and 0.5 A at full level.
- [ ] Sweep slowly from 200 Hz to 10 kHz. There must be no crackling, clicking or vibration of the body. Listen to a speech recording with and without the foam of the air chamber and the foam round the speaker, with the speaker's lower edge sealed with thin silicone, with and without the magnets, on the table and in the Dock. Measure the sound level at 10 cm and 1 m. There must be no pop when it turns on and off.
- [ ] While sound plays check the Wi-Fi range, Ethernet errors and flicker of the screen. Measure the temperature of U19 and the speaker after 10 minutes at full level.

## 3. Measurement files

The [voltage tool](../tools/revd_scope.py) takes UTF-8 CSV with a decimal point, a comma as separator, seconds and volts. Choose a window of steady operation. The first column is `time_s`, followed by at least one of the channels named in the table. Rising time stamps, the peak and the lowest value, runs outside the limits and the observed duration are reported. Examine the ramps at start-up and the phase of turning off separately. If a violation shows in a single sample, its duration cannot be known. Events between samples, the probe's uncertainty and the supervisor's response have to be examined separately.

| CSV channel | Accepted range | Comment |
|---|---|---|
| p4_v, c5_v | 3.0–3.6 V | The chips' main supplies. 2.9886 V is also the highest corner of the falling reset |
| phy13_v, phy31_v | 3.135–3.465 V | [IP101G Table 10](reference/IP101G_preliminary_datasheet_lcsc.pdf) |
| io4_v, io6_v | 3.135–3.465 V | The project's target for the common rail at U1.62/96. The P4's IO alone 1.65–3.6 V |
| hp_v, psram_v | 0.99–1.30 V and 1.65–1.95 V | P4 table 5-2 |
| mipi_v, usbphy_v | 2.25–2.75 V and 2.97–3.63 V | P4 table 5-2 |
| dock_vbus_v | 8.0–9.45 V | 9 V contract ±5 %, 0.55 V lost in the cable. The input capacitors' limit is 25 V |
| dock_5v_v, dock_led_v | 4.82–5.36 V | The calculated range of U9 and U10 ±0.1 V |

For the [timing tool](../tools/revd_timing.py) every prototype and test condition is a separate CSV. The header is `metric,value_ns,uncertainty_ns`. The measured interval and the total time uncertainty are given in nanoseconds. The same measurement may take several rows. A missing measurement, a single violation or a result that is not sufficient with its uncertainty gives a failing exit code. Finding the interval in the raw waveform and verifying the signal level are up to the person who measures.

| Measurement | Measured interval and criterion |
|---|---|
| p4_stable, c5_stable | From the moment all supplies concerned are stable until EN rises, ≥50 µs each. For the P4 all start-up supplies of the data sheet, VDD_IO_4 and VDD_IO_6 included |
| p4_reset, c5_reset | EN below the reset threshold for ≥1 ms and ≥50 µs in this order |
| p4_strap_hold, c5_strap_hold | Strap levels kept after EN's rise for ≥3 ms |
| phy_power_spread | The largest difference in arrival between the PHY's supplies ≤30 ms |
| phy_power_lead, phy_x1_lead | From the moment all supplies, and X1, are valid until U7.32 rises, ≥11 and ≥10 ms in this order |
| phy_reset | U7.32 low for ≥10 ms |
| phy_strap_setup, phy_strap_hold | Straps stable ≥10 µs before and ≥2.63 ms after the reset's rise |
| phy_clock_wait | From the reset's rise to the first operation that needs the clock ≥10 ms. Verify separately that the external 50 MHz are stable |
| rmii_tx_setup, rmii_tx_hold | U7.5/8/9 against U7.10's rising edge: setup ≥4 ns and hold ≥2 ns |
| rmii_rx_delay | From U7.10's rise to RXDV/RXD ≤12 ns. The P4 receiver's margin is examined separately |

The sources are the [Espressif P4 guide, tables 2 and 5](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf), the [C5 module](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) and [IC Plus R01, tables 14, 17 and 18](reference/IP101G_preliminary_datasheet_lcsc.pdf). The last document is a preliminary version.

```sh
python3 tools/revd_scope.py voltage.csv
python3 tools/revd_timing.py timing.csv
```

## 4. Everything together, and the environment

- [ ] USB-C and Dock separately and together, both orders of plugging, short interruptions, unplugging under load and contact bounce. Record the choice of source, the reverse current, ST, 5V_SYS, 3V3, PHY_3V3, the outputs of U10/U16 and the reason for a restart. In a current-limited set-up verify the loss of a single pin, unequal contact resistance and the recovery of the protection. Test flash writes and file integrity during input dips.
- [ ] Apply the [Dock profile](../hardware/firmware-reference/revd_dock.h) with the calibrated voltage. Identity and power source have to be confirmed together. In the Dock V_ACC may be turned on only for the light's switch and with the profile's permission. Record 5V_SYS and the current of both branches with full backlight, full sound and the light line together. At room temperature none of them may be dimmed. Record the peaks while the application starts and stops the C5, and at full load with processor, PSRAM, DSI, Ethernet and Wi-Fi traffic on both bands. There must be no SDIO errors counted, no packet loss, no reset and no hang.
- [ ] PHY address 1, accuracy of 25/50 MHz, straps, MDC/MDIO, 10/100 link, long and short cable and warm reconnection. The high level of TXD0/1 and TX_EN has to be above 80 % of the PHY's VDDIO and the low level below 20 %, with an extra margin for the uncertainty of the measurement. R508 must not be fitted. Examine TDR, eye, ringing, EMI/ESD and isolation together with the magnetics, socket, cable and connector.
- [ ] On the panel IOVCC, reset, TP401 TE, DSI colour bars, the power order of the document, flicker of the light and the return from a blank screen. The LED voltage at TP402/403 and the current through R409 at full duty. [Startek §5.4](reference/KD040WXFID017_spec_v1.2.pdf) gives 35 mA as the lower and 40 mA as the typical value. Do not aim above 40 mA for the sake of its life. Promise no brightness before full brightness and the temperature range are measured. The user key, the accessory ID, the accessory USB and the fault input are tested separately.
- [ ] Thermal balance with the closed body, free and in the Dock, at the lowest and highest target ambient, under steady load and under restricted load. Record the internal sensors of U1/U2 together with the temperatures of the panel, the glass, the rear, U17, U13, U4, U8, the Dock's U9, U10, L1, L2, the LED strip, the outside of the shell and the socket. Verify the states reduced, hot, stop, missing sensor and recovery of the [example heat policy](../hardware/firmware-reference/revd_thermal.h) under real load. Safety to touch and the compliance of the final product have to be judged by a competent laboratory.
- [ ] Screws, force of the magnets, plugging the wrong way round, drops and pressure on the screen. As the project's endurance test 50 plugging cycles are proposed for socket and header, with a check of contact resistance and link every 10 cycles.
- [ ] While the Core runs on USB-C without the Dock, try the rear socket's nine GPIO, its 3V3 and P1.b12 by the [pin list](rear-socket.md). Short P1.b12: GPIO14 has to fall.
- [ ] On the side of the application complete the network change, the screen contents, the integrity of records at a power cut, update and rollback, the production configuration and the product's security checks in a separate test environment. Do not start series production without measurement files and a record of corrections.

### Dock cover and USB-C lock

- [ ] Measure the cable's plug from the socket's face to its rear end and take the lock of that length from the set (24–31 mm). With the plate closed pull the cable with 50 N: the plug must not move by more than 1 mm, and J1's solder joints have to stay sound.
- [ ] Put the plate on and take it off 50 times. The spring arms must show no whitening and no crack. The Dock must not open when it is lifted by the plate or pulled with 1 kg.

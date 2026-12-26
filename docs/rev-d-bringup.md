# Maratus Rev D · Prototype acceptance plan

No box of this plan has been completed physically. For every test, record the board serial number and chip markings, the [PCB digest](../reports/rev-d/boards.sha256), the firmware version, the load, source and cable used, the ambient temperature, the instrument model, the probe, the bandwidth and the raw trace. Outside a limit, stop applying power. A schematic, solder or supply problem must be solved first.

## 1. Before fabrication and unpowered assembly

- [ ] Have the fabricator check the [assembly](../reports/rev-d/assembly.csv), the [pad report](../reports/rev-d/factory.txt), the [exceptions](layout-brief.md), the real manufacturer's stack-up and the final Gerber together. Get a written CAM result for the layer order, dielectric thickness, finished copper, impedance coupon, planarised filled and copper-capped vias, 0.20 mm pads, mask bridges, 0201 placement and the stencil.
- [ ] Verify the markings of U1 P4NRW32X and U2 C5-WROOM-1U-N8R8, the P4 v3.x compatibility, the panel variant and the real J2 latch direction. R314/R315/R508 are not fitted. P108, P109, P205, P206, P207 and P209 are not fitted. On the Core's back, SW701, D703 and P1 are fitted as well. The base board's 18 manual items include U7, Q3, D3 and C107. A top-side BOM alone is not enough.
- [ ] With X-ray/AOI, check wetting, solder bridges and solder escaping into vias under the P4's segmented EP, U6, U7, U13, the ESD arrays and Dock U1/U4/U6. Take dimensions on a prototype for the J1 shell and fixing holes, the two USB-C connectors, J2, the springs, the wire and the covers.
- [ ] Check that there is no lasting short circuit from 5V_SYS, 3V3, PHY_3V3, VDD_HP, VDD_FLASH, VDD_PSRAM, VDD_MIPI, VSAFE, CC_3V3 or LED_A to GND. Take the effect of the protection diodes and capacitors in the circuit into account. U17.3 → 3V3. **Dock U5.3 must stay unconnected**. [TI TPS709 §7.4](reference/tps709.pdf) asks that the EN pin is not connected to VIN.
- [ ] With no power, match the panel against [all 20 rows](../reports/rev-d/fpc.txt). Seen from the front, panel 20 → J2.1, panel 1 → J2.20. The assumption of two folds and a mounting without twist must agree with the real contact face. Panel 4/2 → LED_A/K. Do not remove the cable under power. Check the voltage on C404 and LED_A and wait for it to discharge.
- [ ] On Dock J3 and contact board J1, find the order below by a continuity measurement, starting from the pin marked 1. PATH_A and PATH_B must not be connected to each other before the Core is fitted. The contact identity is 1 kΩ between ACC_ID and GND. Each Ethernet pair must be twisted on itself.

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| J3 → J1 | PATH_A | PATH_B | GND | TX+ | TX− | GND | RX+ | RX− |

## 2. Start-up one at a time

- [ ] Use a current-limited 5 V source, a suitable USB-C source controller and current measurement. At first, keep the panel, Dock and accessory disconnected, the light off and the resets low. After the short-circuit scan, raise the loads step by step. Tell a collapse caused by current limiting apart from an adapter or board fault. Do not apply PD voltages other than 5 V, or passive PoE.
- [ ] On the Core: TP101 5V_SYS, TP102 main 3V3, TP103 V_ACC, TP104 GND. When measuring, use the same part's return with a short ground spring or a differential probe. Compare TP102 simultaneously with U2.2 and with the 3V3 near U1. Check U17's input at C509, its output at C510 and the other ends at C220/C232 and U7.13/31.
- [ ] TP201 and C249 VDD_HP, TP202 VDD_FLASH, TP203 VDD_PSRAM, TP204 VDD_MIPI. Measure FLASH at the supply pins of the [W25Q128JV](reference/W25Q128JV_RevF_03272018.pdf) as well. For the P4's dynamic HP setting and the MIPI LDO that firmware switches on, record the operating phase. [P4 table 5-2 and the start-up timing](reference/esp32-p4_datasheet_en.pdf) apply.
- [ ] Run flash reads together with PSRAM and DSI load. On the same trigger, record the minimum, maximum, ringing and recovery time at C222.1 near U1.71, at C209.1 near U1.30 and on the external flash U3.8, each against its local GND. The [DC model](../reports/rev-d/flash.txt) does not cover transient droop and ringing.
- [ ] Under the same load, enable SDIO and C5 transmission. Check 3V3 at C247.1 and C248.1 and the voltage at C230.1 near U1.85 with probes on short ground connections. Record VDD_HP at C249.1. Repeat the RMII_TXD1 set-up, hold and level checks with R214 in its new position.
- [ ] TP206 P4_EN, TP207 GPIO35, TP208 GPIO36, TP209/210 UART0. In a normal start-up, release GPIO35. For download, GPIO35 must be low and GPIO36 high. After the strap hold time, detach the fixture before enabling Ethernet. Run USB enumeration in both orientations, the ROM log, the chip revision, flash and a hot PSRAM stress test.
- [ ] TP301 C5_EN, TP302 C5_BOOT, TP303/304 UART, TP305/306 GPIO27/26 and TP307 WAKE. P4 GPIO45 is open drain only. Verify the SDIO sampling edge with C5 GPIO25 high and MTDI low. Do not start RF transmission before a suitable external antenna is connected. Check that the [C5 module](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) and the [change notice](reference/espressif_PCN20251201_C5.pdf) match the delivered product.
- [ ] Run the base board first with a dummy load. Measure VIN before U6, VSAFE after it, CC_3V3 at U5's output, U4 GOOD_BAT, OUT1/OUT2, ALLOW_N, PATH_EN and CC_3A. Record the first start-up with [TPS709](reference/tps709.pdf) under real load, quick re-plugging, the [BQ24392 §8.1.1](reference/bq24392.pdf) charger detection and the [TUSB320LAI Table 3](reference/tusb320lai.pdf) state transitions.
- [ ] Try no source, default Type-C current, SDP, BC1.2 DCP/CDP, 1.5 A and 3 A Type-C, both plug orientations, slow insertion and a step back from 3 A to 1.5 A. Without BC permission, the arms must not switch on at default current. The 3 A arm setting must be enabled only while OUT1 and OUT2 are low. In each current class, measure the two arms separately and in total. Under load, record VBUS, the source's current allowance, the [TPS2553](reference/tps2553.pdf) limiting and the [TPS259531](reference/tps2595.pdf) retries.

## 3. Measurement files

The [voltage tool](../tools/revd_scope.py) uses UTF-8 CSV, a decimal point, a comma as separator, seconds and volts. Select the window of steady operation. The first column must be `time_s`, followed by at least one of the channels named in the table. Increasing time stamps, the peak and the lowest value, out-of-limit runs and the observed duration are reported. Examine the start-up ramps and the power-down phase separately. If a violation shows in a single sample only, its duration cannot be known. Events between samples, probe uncertainty and the supervisor's response must be examined separately.

| CSV channel | Acceptance range | Comment |
|---|---|---|
| p4_v, c5_v | 3.0–3.6 V | Main supplies of the chips. 2.9886 V is also the highest falling reset corner |
| phy13_v, phy31_v | 3.135–3.465 V | [IP101G Table 10](reference/IP101G_preliminary_datasheet_lcsc.pdf) |
| io4_v, io6_v | 3.135–3.465 V | Project target for the shared rail at U1.62/96. The P4 IO alone allows 1.65–3.6 V |
| hp_v, psram_v | 0.99–1.30 V and 1.65–1.95 V | P4 table 5-2 |
| mipi_v, usbphy_v | 2.25–2.75 V and 2.97–3.63 V | P4 table 5-2 |
| dock_vin_v | 4.75–5.25 V | U4 operating range |
| vsafe_v | 4.3–6.5 V | The lower limit is a screen for U5's line regulation, the upper limit the U2/U3 operating value. 7 V is the absolute maximum. Normally 5 V is expected |
| cc3_v | 3.135–3.465 V | 3.3 V ±5 % project screen |

For the [timing tool](../tools/revd_timing.py), each prototype and test condition is a separate CSV. The header is `metric,value_ns,uncertainty_ns`. The measured interval and the total time uncertainty are written in nanoseconds. The same measurement can appear on more than one row. A missing measurement, a single violation or a result that falls short once the uncertainty is allowed for gives a failing exit code. Finding the interval from the raw waveform and verifying the signal level are the job of the person who measures.

| Measurement | Measured interval and criterion |
|---|---|
| p4_stable, c5_stable | From all relevant supplies becoming stable until EN rises, each ≥50 µs. For the P4, all start-up sources in the data sheet, VDD_IO_4 and VDD_IO_6 included |
| p4_reset, c5_reset | EN below the reset threshold, ≥1 ms and ≥50 µs respectively |
| p4_strap_hold, c5_strap_hold | Strap levels held after EN rises ≥3 ms |
| phy_power_spread | Largest difference in arrival between the PHY supplies ≤30 ms |
| phy_power_lead, phy_x1_lead | From the moment all supplies and X1 respectively are valid until U7.32 rises, ≥11 and ≥10 ms |
| phy_reset | U7.32 low ≥10 ms |
| phy_strap_setup, phy_strap_hold | Strap stability relative to the reset release, ≥10 µs before and ≥2.63 ms after |
| phy_clock_wait | From the reset release to the first operation that needs the clock ≥10 ms. Verify separately that the external 50 MHz is stable |
| rmii_tx_setup, rmii_tx_hold | U7.5/8/9 set-up ≥4 ns and hold ≥2 ns relative to the rising edge of U7.10 |
| rmii_rx_delay | From the rise of U7.10 to RXDV/RXD ≤12 ns. The P4's receiver margin is examined separately |

Sources: [Espressif P4 guide Tables 2 and 5](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf), [C5 module](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) and [IC Plus R01 Tables 14, 17 and 18](reference/IP101G_preliminary_datasheet_lcsc.pdf). The last document is a preliminary version.

```sh
python3 tools/revd_scope.py voltage.csv
python3 tools/revd_timing.py timing.csv
```

## 4. Combined operation and environment

- [ ] USB-C and Dock separately and together, both plug-in orders, a short interruption, removal under load and contact bounce. Record the source selection, reverse current, ST, 5V_SYS, 3V3, PHY_3V3, the U10/U16 outputs and the restart cause. On a current-limited set-up, verify the loss of a single spring, unequal contact resistance and the protection's recovery. Test flash writes and file integrity during input dips.
- [ ] Apply the [Dock profile](../hardware/firmware-reference/revd_dock.h) with a calibrated voltage. The identity and the power source must be verified together. V_ACC must stay off on the Dock. The PWM must be dimmed before sound. Record the peaks while the application brings the C5 up and stops it, and while it generates full-load processor, PSRAM, DSI, Ethernet and dual-band Wi-Fi traffic. SDIO error counts, packet loss, resets and lock-ups must not occur.
- [ ] PHY address 1, 25/50 MHz accuracy, straps, MDC/MDIO, 10/100 link, long/short cable and hot reconnection. The high level of TXD0/1 and TX_EN must be above 80 % of the PHY's VDDIO and the low level below 20 %, each with an extra margin equal to the measurement uncertainty. R508 must not be fitted. Examine TDR, eye, ringing, EMI/ESD and isolation together with the magnetics, the two springs, the cable and the connector.
- [ ] On the panel: IOVCC, reset, TP401 TE, DSI colour bars, the power sequence in the document, light flicker and return from a blank screen. LED voltage at TP402/403 and the current through R409 at full duty. [Startek §5.4](reference/KD040WXFID017_spec_v1.2.pdf) gives 35 mA minimum and 40 mA typical. For lifetime, do not aim above 40 mA. Do not commit to a brightness before measuring full brightness and the temperature range. The buzzer current, user key, accessory ID, accessory USB and fault input are tested separately.
- [ ] Thermal equilibrium with the housing closed, free-standing and on the Dock, at the lower/upper target ambient, under continuous load and restricted load. Record the U1/U2 internal sensors together with the temperatures of the panel, glass, rear face, U17, U13, U4, U8, the Dock's power switches and the springs. Verify the reduction, wait, missing-sensor and recovery states of the [example heat policy](../hardware/firmware-reference/revd_thermal.h) under real load. Touch safety and end-product compliance must be assessed by a competent laboratory.
- [ ] Drawer, latch, magnet force, insertion the wrong way round, drops and screen pressure. Check the centre of each spring with marking dye. Measure the nominal 0.9 mm compression; it must not bottom out. 1,000 insertion cycles, with a contact resistance and link check every 100 cycles, are proposed as the project's endurance test.
- [ ] On the application side, complete the network transition, screen contents, record integrity on interruption, update and rollback, production configuration and product security checks in a separate test environment. Do not go into series production without the measurement files and a correction log.

# Maratus Rev E · Design specification

26 December 2026 · KiCad 10 · Core E5, Dock base board and contact board E9 · Electrical and mechanical targets for the prototype

References in this version belong to the [schematic and board sources](../hardware), the [function map](../hardware/inputs/rev-d-pin-functions.csv) and the [layout figures](layout-brief.md). The numerical assumptions are listed separately in the [review report](../reports/rev-e/README.md). The documents of Rev B, Rev C, Rev D and the six-layer version belong to past revisions.

## Product and connections

| Function | Rev E |
|---|---|
| Main processor | Core U1 ESP32-P4NRW32X, designed for v3.x, 32 MB PSRAM in the package, U3 W25Q128JVSIQ 16 MB external flash |
| Radio | U2 ESP32-C5-WROOM-1U-N16R8 (16 MB flash, 8 MB PSRAM), [v1.2](reference/espressif_PCN20251201_C5.pdf) when ordered as C54951857, 3.3 V SDIO, external 2.4/5 GHz antenna. Verify the space round the antenna, the bend of its cable and the performance inside the final body |
| Display | Startek KD040WXFID017, 480 × 480, two data lanes MIPI DSI. J2 with 20 contacts, Hirose FH34SRJ-20S-0.5SH(50) |
| Wired network | Core U7 IP101GRI RMII, P1 → contact board → ready-made ten-wire cable → Dock J2 Würth 7499010121A, 10/100 Mbit/s. The RJ45's LED pins are not used. Ethernet is optional; when it is not used, a plug closes the opening in the Dock |
| USB-C | Core J1 for service and power, its mouth 0.6 mm inside the body's face. Dock J1 under the cover, power only, 9 V PD. GCT USB4105-GF-A on both |
| Rear | Core P1, 2 × 12 socket, 2.54 mm. Its counterpart in the Dock is a 24-pin header. Without the Dock it is a socket for developers: nine free GPIO, USB, 3V3 and a switched 5 V. [Pin list and limits](rear-socket.md). In the Dock V_ACC only turns on the light's switch; while the light is on, P1.b12 carries 5 V |
| Light line | In the Dock. Fed by a converter of its own on the base board. The contact board's J2, JST S3B-PH-SM4-TB, gives 5 V, data and GND to the addressable 5 V LED strip in the Dock's upper rim. The Core alone has no light. The strip and its cable are not part of the assembly |
| Mechanics | Core 8 layers 1.2 mm, base board 4 layers 1.6 mm, contact board 2 layers 1.6 mm. The Core is joined to the Dock by 24 pins and an M4 screw from inside; four magnets position it. The base board hangs on the shell's pillars with four M2 screws. The bottom plate has no screws. A [locking part](../mechanical/dock/maratus-rev-e-usb-lock.stl) between the USB-C plug and the rear wall holds the plug |

### Choice of the source

- **The Dock** needs a USB-C PD charger that gives 9 V, with at least 2 A at 9 V (18 W and more). On a 5 V charger that offers no 9 V, on a computer's port, on a BC1.2 charger and on an A–C cable it stays off. The RJ45 carries data only. An installation with PoE needs a compatible isolated active splitter.
- **On the Dock base board** J1 → VBUS_9V → input switch U11 → 9V_SW → two equal converters [TPS62933](reference/tps62933.pdf), 3 A each. U9 makes 5V_DOCK for the Core: two wires of the cable → two separate pins → Core VIN. U10 makes 5V_LED for the light line only. U8 [HUSB238](reference/husb238.pdf) asks the charger for 9 V: R120 6.04 kΩ selects the voltage, R121 10.5 kΩ at least 2 A. Both outputs are 5.09 V with 53.6 kΩ and 10 kΩ, 4.92–5.26 V with tolerances. Because the converters are in the Dock, the loss in the cable does not reach the Core.
- **The input switch U11** [TPS259474A](reference/tps25947.pdf) keeps everything behind it off until the voltage is right. R130 402 kΩ, R131 28 kΩ and R132 52.3 kΩ set the window at J1: it opens at 7.21 V (6.92–7.54 V with tolerances), closes at 6.55 V (6.29–6.88 V), cuts above 11.07 V (10.63–11.57 V) and comes back below 10.05 V. A source that stays at 5 V never opens it. It raises 9V_SW in about 10 ms (C132 2.2 nF), so the converters' capacitors draw less than 0.1 A. Until then only C117 and C131, 2 µF, hang on VBUS; USB Type-C allows 10 µF. Above 2.78 A (2.44–3.05 A, R133 1.2 kΩ) it cuts after 1.8 ms (C133) and tries again by itself every 110 ms until the fault is gone: nobody has to pull the plug, which is locked under the cover. The Dock needs at most 2.06 A.
- **If R120 is open, U8 asks for 20 V.** U11 then stays closed. U8 stands 30 V, U11 28 V, C117 and C131 25 V, and D1 SMAJ22CA carries nothing below 22 V. The Dock stays off; nothing should take harm. D1 protects the input against surges, D2 the CC pins. The converters have a condition of their own behind U11: 100 kΩ and 21.5 kΩ turn them on at 7.35 V at the latest (nominal 6.77 V) and turn them off above 5.69 V (nominal 6.40 V).
- J1's D± pins are not connected. The branches to the Core have no current limit of their own; the Core's U6 input limits their sum (at least 2.00 A). One JST PH contact carries 2 A.
- **On the Core** U6 TPS2121RUXR has the rear VIN on IN1 and J1's VBUS on IN2. Its output is 5V_SYS. With feedback over XREF and ST a sufficient VIN is preferred. Reset and reverse current into the host at a change of source are to be examined on the prototype. U15 TPS3700 and U14 TS3USB31E separate the service D± path by the level of VBUS. For the Core on its own the application sets the permitted input current.
- For the service VBUS of J1, R708 is [31.6 kΩ](reference/yageo_rt_series.pdf) and R709 [3.92 kΩ](reference/vishay_tnpw_e3.pdf). Both are 0402, 0.1 % and 25 ppm/K. U15 B pulls U14's OE low at 3.62 V rising and releases it at 3.57 V falling, nominal. The [calculation of the three conditions and its sources](../reports/rev-e/README.md#2-vbus-detection-of-the-service-port) covers the USB 2.0 session threshold, the Type-C 5 V disconnect target and the possible back-feed through D701. The GPIO24/25 USB Serial/JTAG switch does not take over the Type-C state handling.
- The Dock's J2 shell and pin 8 are on CHASSIS. It is connected to GND through C105 1 nF and, in parallel, R103 1 MΩ 1 % [RV1206](reference/yageo_rv_series.pdf). The resistor's working limit of 500 V does not set the system's surge strength. An ESD test with the touchable body and the cable is needed.
- The order code of the Core's L401 is [LPS4018-472MRC](reference/coilcraft_lps4018.pdf), 4.7 µH. For U17.5 and C510.1 there is TP501 on the front, for the local return TP502.
- U13 TPS62130RGTR and L101 make 3V3 from 5V_SYS. R119 31.2 kΩ and R120 10 kΩ, both ±0.1 %. The nominal output is 3.296 V. U4 TLV62569DBVR makes VDD_HP. The P4's internal LDO outputs go to the FLASH, PSRAM and MIPI loads. Panel IOVCC is 1.8 V. U8 TPS61169 drives the backlight. U9 TPS2553 drives V_ACC: it feeds the device in the rear socket, and in the Dock it turns on the light's switch. With R409 5.62 Ω ±1 % the nominal LED current at full brightness is 36.30 mA.
- At the input U1.75 VDD_LDO, C247, C226 and C248 are connected directly on the top layer. The connection from the output U1.71 VDDO_FLASH to U1.30 VDD_FLASH_IO runs in parallel on In2.Cu and B.Cu between two vias. U3.8 is on VDD_FLASH too. The [geometry targets and the distance that stays open](layout-brief.md) are followed separately.
- U17 [TPS7A2033PDBVR](reference/tps7a20.pdf) makes PHY_3V3 from the input 5V_SYS. Its EN follows the main 3V3. C509 is 4.7 µF, C510 22 µF. IP101GRI U7.13 and U7.31 with C501–504, R512 and R514–517 are on this supply. To reduce the difference in tolerance between RMII's two ends, the P4's VDD_IO_4 (U1.62), VDD_IO_6 (U1.96), C220, C232 and the GPIO35/36 resistors R214/215 are on PHY_3V3 as well. This supply is always needed. U17 is fitted even when Ethernet is not used. U1.51 VDD_USBPHY is on the main 3V3. C306–308 add 66 µF in total to the main 3V3, C309–310 add 200 nF in total. At start-up the PHY reset is held low. Measure the back-feed between the P4's RMII drivers and the MDIO pull-up before both 3.3 V supplies are stable.
- U10/U16 TLV803EA29DBZR for P4_EN and C5_EN are open drain, 2.93 V nominal. The operating range of the main 3.3 V supply is 3.0–3.6 V for both ESPs. For U7.13 and U7.31 it is 3.135–3.465 V by [IP101G R01 Table 10](reference/IP101G_preliminary_datasheet_lcsc.pdf). This narrower range is checked separately at the load. The supervisor circuit alone does not meet the supply-monitoring test.

### Start-up and faults

By tables 2 and 5 of the [P4 design guide](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf) the external 3.3 V supplies have to be stable at least 50 µs before CHIP_PU rises. A reset gives at least 1 ms of low level, and a start-up 3 ms of strap hold time. For the [C5 module](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) the values are 50 µs, 50 µs and 3 ms. The start-up time in U17's data sheet is for 1 µF and 1 mA. Measure with the real load that both supplies are stable before U10 and U16 are released. These supervisors see the main 3V3 only. External UART or GPIO drivers must not feed a board without power.

Tables 14, 17 and 18 of the [preliminary IP101G data sheet](reference/IP101G_preliminary_datasheet_lcsc.pdf) are carried into the [test order](rev-e-bringup.md). R513 pulls GPIO51 low. Hold the reset low until all of the PHY's supplies and the 25 MHz are stable. The application has to verify the PHY address, the clock and the link at the first start and after a restart. RMII must not be started before the 50 MHz clock is there. GPIO35 is both a P4 strap and TXD1. The programmer has to release this pin while Ethernet runs.

### Light line

- **Place.** On the upper rim of the Dock's shell, right under the Core. A 2.7 mm wide LED strip stands in a channel of the shell and lights a translucent ring. The ring is the Dock's upper rim. Its 0.9 mm lip reaches into the Core's rounded rear edge and closes the gap between them. The Core holds the ring in place.
- **J2** is on the back of the contact board. 1 5 V, 2 data, 3 GND, 2 A per contact. The JST PH plug is PHR-3.
- **5 V** come from U10 on the base board over a wire of their own. On the contact board [TPS2553](reference/tps2553.pdf) U2 turns them on with V_ACC (GPIO13, P1.b12, over R107 and R105) and limits them to 1.02–1.21 A with R104 23.2 kΩ. GPIO13 is low at start-up, so the light starts off. C104 470 µF carries the pulses of LEDs that light at the same moment. A short circuit in the strip does not touch the Core's supply and does not pull GPIO14 low: U2 limits and pulls its fault line low, which goes over P1.b8 to the Core's GPIO12 (10 kΩ pull-up in the Core). The firmware then turns GPIO13 off.
- **Data** come from GPIO22 over P1.b11. [SN74LVC1T45](reference/sn74lvc1t45.pdf) U1 raises the level from 3.3 V to 5 V, R102 470 Ω is in series. U1's 3.3 V come from P1.a5. Some WS2812B types on 5 V need at least 3.5 V for a high level. U1's 5 V side is behind U2: while the light is off, its output is high-impedance and the P4 does not feed the LEDs through the data line. R103 100 kΩ holds the line low at start-up.
- **Temperature.** The thermistor TH101 on the contact board ([Murata NCP15XH103F03RC](reference/murata_ntc_r44e.pdf), 10 kΩ) serves two purposes. [TPS3700](reference/tps3700.pdf) U3 turns U2 off without software when the board reaches 78–84 °C and releases it again about 1 °C lower. It also turns U2 off when TH101 or its line is open (R109 634 kΩ, R110 100 kΩ: above 2.94 V) or shorted. The same voltage goes over R108 100 kΩ to P1.b9, the Core's GPIO20 (ADC1 channel 4): 1500 mV at 25 °C, 850 mV at 50 °C, 517 mV at 70 °C. Below 0.2 V is a short circuit and above 3.0 V a broken thermistor; both have to count as very hot. GPIO20 has to stay an input in the Dock. A [calculation](../reports/rev-e/dock-heat.txt), not a measurement.
- Outside the Dock GPIO22 is open to developers. The firmware must send light data only after the Dock's identity is confirmed.
- The LEDs are programmed one by one. 50 LEDs at full white want about 1.8 A and make 9 W of heat, which the narrow channel cannot get rid of. That is why the average total is 1 A. The [calculation](../reports/rev-e/light.txt) shows the strip at 1 A 38–50 °C above the room's temperature. For this, six pieces of aluminium tape stick to the channel's inner wall, go through the six slots in its floor and down the inside of the shell. Without the tape it is 67–84 °C. By this estimate the strip can reach 75 °C in a room of 25 °C: the shell is printed in ASA, the ring in clear PC. PLA softens, PETG is at its limit.

### Speaker

- **LS701** [FUET FS-1340](reference/fuet_fs-1340.pdf), 13 × 13 × 4 mm, 8 Ω, rated 1.0 W, 1.5 W at most. It is surface-mounted. It plays speech and melodies. Its resonance is at about 1 kHz; bass below that stays weak. A second choice for the same pads is the [Same Sky CMS-131304-SMT-TR](reference/cms-131304-smt-tr.pdf), rated 0.7 W. If it is fitted, the digital level must be −2 dB at most in every case.
- **U19** [MAX98357AETE+T](reference/max98357a.pdf) takes the digital sound (I2S) and drives the speaker from 5V_SYS. No separate audio converter is needed. GAIN_SLOT is tied to 5V_SYS, the gain is 6 dB. At full level the output is about 2.54 Vrms, 0.8 W into 8 Ω. Even with the gain's tolerance the speaker's 1 W rating is not exceeded.
- **Firmware.** Standard I2S, 16 bit, sampling at 16–48 kHz. The amplifier plays the left channel. Start the clocks first, then raise GPIO6. To turn off, first take the sound down to zero, then lower GPIO6. While GPIO6 floats, the 100 kΩ resistor inside U19 keeps the sound off. Filter out what is below 700 Hz in firmware, so the speaker is not strained for nothing.
- **Current.** At full level it draws a peak of 0.5 A at most from 5V_SYS. In the Dock full level may be used with the light line on too, because the Dock starts only with a source of sufficient power. When the Core is fed over its own USB-C and the source does not advertise 3 A, the digital level must be −6 dB at most. The peak then stays below 0.15 A. −6 dB also applies when a device in the rear socket is fed from P1.b12, or the total load [can exceed](../reports/rev-e/transient.txt) U6's lowest limit of 2.00 A.
- **Recordings** need no extra memory. One second is about 8 kB in ADPCM and 4 kB in MP3. In the 16 MB flash every 1 MB holds about two to four minutes of speech.
- **Air chamber.** The air behind the speaker passes through four slots in the board into the closed chamber on the body's floor. A 0.5 mm closed-cell foam lies on the chamber's wall. The sound leaves at the front and goes to the left row of holes in the lower edge. Soft foam goes on the speaker's front edge and both sides. Without the foam the air inside the body swallows most of the sound.

## Firmware connections of the P4

| Signal | GPIO | First start and use |
|---|---|---|
| Display | 2, 3 | BL PWM and the panel's active-low reset. Keep the light off during reset. Set LDO3 to 2.5 V. When TP204, 1.8 V and 3.3 V are ready, start the panel in the maker's order |
| Sound | 5, 6, 7, 8 | I2S DIN, amplifier enable, LRCLK, BCLK. Sound is on while GPIO6 is high, low at start-up. [Details](#speaker) |
| Key | 9 | Active low. Short and long presses in the [Wi-Fi set-up](#wi-fi-set-up) |
| Rear socket | 10/11, 12, 20/21/22, 26/27/32 | Nine free GPIO, each with 100 Ω in series. [Suggested use](rear-socket.md) |
| Accessory 5 V | 13, 14 | PWR_EN, FLT_N. GPIO13 is low at start-up. In the Dock it is turned on for the light line only |
| Light line | 22 | In the Dock only. LED data over RMT (Espressif `led_strip`), from pin b11 of the rear socket. GPIO13 for the 5 V. If GPIO12 (fault line of the strip's switch, pin b8) or GPIO14 stays low for 20 ms, turn off and do not retry by itself |
| Dock temperature | 20 | In the Dock only. ADC1 channel 4, pin b9 of the rear socket. It has to stay an input. [Voltages](#light-line) |
| Source and identity | 15, 16, 17 | ST, ACC_ID_ADC, VSYS_SENSE. About 0.30 V with the 1 kΩ identity and the 10 kΩ pull-up. A 200/100 kΩ divider and 100 nF for VSYS. Calibrate the ADCs |
| Core USB-C | 18/19, 24/25 | CC1/CC2 ADC and service DM/DP. Do not turn on high loads before the source's permission is certain. On a 1.5 A source sound at −6 dB at most, on a 3 A source full |
| C5 SDIO | 42/41/43/44/39/40 | CLK/CMD/D0/D1/D2/D3, slot 1, GPIO matrix, 4 bit. R302–307 0 Ω, R308–312 and R318 51 kΩ |
| C5 control | 0, 45, 46, 47, 48 | WAKE, EN open drain, BOOT normally high, C5 RX, C5 TX. R313 and R316 are fitted, R314 and R315 stay empty |
| RMII receive | 28/29/30 | CRS_DV, RXD0, RXD1. Inputs during the PHY's reset and strap sampling |
| RMII transmit | 34/35/49 | TXD0, TXD1, TX_EN. The programming adapter releases GPIO35 at a normal start |
| PHY management | 31/52, 51, 50 | MDC/MDIO, active-low reset, 50 MHz external input. R506 fitted, R508 empty. PHY address 1, MDC 2.5 MHz at most in the beginning |
| Service UART | 37/38 | TXD/RXD. For download, reset with TP206 while TP207 is low and TP208 high |

### Wi-Fi set-up

The Core has no touch. Without a stored Wi-Fi the screen shows two ways, and the key selects one. The times are starting values, not tried on a device.

- **Key.** A press shorter than 0.5 s changes to the other way. When it is held, a bar begins to fill after 0.3 s, and at 1.5 s, when it is full, the way is selected. Letting go early selects nothing. With a way open, a short press goes back to the choice.
- **Phone.** The C5 opens its own network (SoftAP, WPA2, a different password on every device). The QR on the screen (`WIFI:T:WPA;S:…;P:…;;`) takes the phone into this network. Network and password are entered on the device's own page, then the pairing code appears.
- **Computer.** The Core's J1, the P4's USB Serial/JTAG (GPIO24/25) and a page that uses Web Serial (Chrome, Edge). If the page is signed in to the account, it can do the pairing too. While the Core is in the Dock, the power comes from the Dock. The Dock's J1 carries no data.
- **The choice is the user's.** The screen waits until a choice is made: no way opens by itself, neither after a time nor when a USB cable is plugged in. While the Core is in the Dock, the key is under the bottom plate; for the set-up the plate comes off, or the Core is set up before it goes into the Dock.
- **Ethernet.** With a cable plugged in and a link, the Wi-Fi set-up is skipped.

### Example for the Dock in the application

[revd_dock.h](../hardware/firmware-reference/revd_dock.h) contains no microcontroller drivers. The application, which verifies the power and contact state, resets the state at every change of source and calls the example every 1 ms with the measured 5V_SYS. The identity alone does not show which source is selected. With an unknown source PWM, sound and V_ACC stay off.

- To start, 4.3–5.5 V are needed for 50 ms; while running it stops below 3.9 V or above 5.5 V. These thresholds are temporary choices of the project. The divider's time constant of about 6.7 ms hides events of microseconds.
- Backlight, sound and light line do not dim one another. All three at full level together have been [calculated](../reports/rev-e/dock-paths.txt): 325 mA are left to a single wire's limit and to the limit of the Core's input, 1.3 A to the 3 A of the Core's converter, and 128 mA to a 2 A charger. The lowest 5V_SYS is 4.36 V. While the backlight turns on, it rises by one point per ms at most.
- The LEDs' total average, idle current included, is 1 A at most. One colour (0.6 A) and the rainbow (0.9 A) are below that at full brightness. For white the firmware uses the fixed level that gives 1 A, about 56 %. This level does not change with screen and sound; only [in a very hot room](#temperature-and-power-management) the light goes off. The LEDs work in pulses, their peak current is above the average and has to be measured.
- In the calculation the remaining wire stays below its 2 A limit even when one wire or pin is broken completely. This is a margin for a fault; running on one wire is not the intention. How the current is shared is verified separately on the hardware.

### Temperature and power management

The device has to work in a room of 50 °C, in the Dock and without it. In a very hot room the light line goes off and the screen dims; when the room is normal again, both come back by themselves. [revd_thermal.h](../hardware/firmware-reference/revd_thermal.h) judges the inner temperature of the two chips and TH101 in the Dock once per second:

| State | When | What happens | Way back |
|---|---|---|---|
| Normal | | Nothing is dimmed | |
| Reduced | A chip at 85 °C, a missing measurement, or start-up | Only background work of processor and radio is postponed | 20 s below 80 °C |
| Hot | A chip at 90 °C or the inside of the Dock at 70 °C | The light goes off, the screen at 40 % at most, no firmware update starts | In the Dock 5 minutes with the chips below 70 °C and the inside of the Dock below 44 °C, the Core alone 5 minutes below 80 °C |
| Stop | A chip at 95 °C | Screen, sound and light go off | 10 minutes below 80 °C |

The thresholds for the way back are low, because the inside of the Dock warms up again when light and screen return. With closer thresholds the light went on and off several times per hour in the model. By the heat model that calculates Core and Dock together, the light goes off in a room of about 40–45 °C and comes back at 32–37 °C. In a room of 50 °C, in normal use, the processor stays at 81–84 °C with the Core alone, and at 79–87 °C in the Dock with the light off and the screen at 40 %. If processor and Wi-Fi run at full load for hours, the stop comes in a hot room. These are estimates; the thresholds are measured and adjusted on the first device.

- **If the firmware hangs.** The task that reads the temperature has to run under a watchdog. When the P4 restarts, GPIO13 falls and the light goes off. If the hang lasts, U3 cuts the light at 78–84 °C on its own, and at once when the sensor breaks. The converters, the power switches and the sound amplifier stop themselves at 135–165 °C inside the chip. The data sheets of the P4 and the C5 name no shut-down of their own.
- **Thermal pad.** Still air conducts heat badly. A soft pad fills the 4.0 mm gap between the back of the board and the floor of the body and carries the heat to the large surface that faces the room. Its place in the board's coordinates is x 20–54, y 9–44 mm, so 34 × 35 mm. In the calculation it cools the processor by 3–6 °C with the Core alone and by 1.5–3 °C in the Dock. The pad must not push the board: at 10 N the board bends by 0.12–0.17 mm. No pad goes between processor and screen: it gains only 2–3 °C and makes a hot spot of up to 90 °C on the screen, whose limit is 85 °C.

The example does not change the real sensor driver, the task's rate or how often Wi-Fi transmits. The application has to take care of these. The internal sensors of the [P4](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/temp_sensor.html) and the [C5](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c5/api-reference/peripherals/temp_sensor.html) do not measure the ambient temperature directly.

## Documents for connection and acceptance

[First power-up, cable order and acceptance measurements](rev-e-bringup.md) • [Assembly lines](../reports/rev-e/assembly.csv) • [KiCad verifications](../reports/rev-e/checks.txt) • [Local maker documents](reference)

The [P4 v3.x migration guide](reference/esp32-p4-chip-revision-v3.x_user_guide_en.pdf) and the [P4 data sheet](reference/esp32-p4_datasheet_en.pdf) are used for the choice of parts and the strap checks. The [C5 module document](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), the [C5 SDIO guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio) and the [SDMMC host document](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html) are the basis for the driver settings.

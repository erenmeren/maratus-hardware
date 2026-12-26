# Core E5: the rear socket

For developers who connect their own hardware to the Core. The socket P1 is on the back, above the USB-C port, under a
plug. It has 24 contacts in two rows at 2.54 mm and takes ordinary jumper wires or a 2 x 12 pin header (0.64 mm square).

> Calculated and drawn, not built or measured. All limits here come from data sheets and from the schematic.

## Pins


Seen from the back, with the USB-C port at the bottom. `a1` is at the top left; a `1` is printed beside it on the board.

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **a** | GND | ETH TX+ | ETH TX- | GND | 3V3 | ETH RX+ | ETH RX- | GND | USB D+ | USB D- | ID | GND |
| **b** | 5 V in | 5 V in | GPIO26 | GPIO27 | GPIO32 | GPIO10 | GPIO11 | GPIO12 | GPIO20 | GPIO21 | GPIO22 | 5 V out |
| **b, proposed use** | | | CLK | MOSI | MISO | SDA | SCL | INT | TX | RX | CS | |

## The nine free GPIO

The names CLK, SDA and so on are a proposal, so that boards from different people fit each other. They bind nobody: the
ESP32-P4's GPIO matrix can lead I2C, UART, SPI, PWM and other slow and medium-speed functions to any of the nine pins.

| Pin | GPIO | Proposed use | Also | On the Core |
| --- | --- | --- | --- | --- |
| b3 | 26 | SPI CLK | | 100 ohm in series, ESD part |
| b4 | 27 | SPI MOSI, Core to device | | 100 ohm in series, ESD part |
| b5 | 32 | SPI MISO, device to Core | | 100 ohm in series, ESD part |
| b6 | 10 | I2C SDA | UART1 TXD | the same, and 10 k to 3V3 |
| b7 | 11 | I2C SCL | UART1 RXD | the same, and 10 k to 3V3 |
| b8 | 12 | INT, interrupt from a device | | the same, and 10 k to 3V3. On the Dock: fault line of the light's switch, low on a short in the strip |
| b9 | 20 | UART TX, Core sends | analog input ADC1 channel 4; the Dock's temperature while the Core is on the Dock | 100 ohm in series, ESD part |
| b10 | 21 | UART RX, Core receives | analog input ADC1 channel 5 | 100 ohm in series, ESD part |
| b11 | 22 | SPI CS | analog input ADC1 channel 6 | 100 ohm in series, ESD part |

None of them is a strapping pin: what is connected here does not change how the P4 starts.

```c
/* ESP-IDF: proposed assignment of the rear socket, Core E5 */
#define SOCKET_SPI_CLK   26
#define SOCKET_SPI_MOSI  27
#define SOCKET_SPI_MISO  32
#define SOCKET_SPI_CS    22
#define SOCKET_I2C_SDA   10
#define SOCKET_I2C_SCL   11
#define SOCKET_INT       12
#define SOCKET_UART_TX   20
#define SOCKET_UART_RX   21
#define SOCKET_5V_OUT_EN 13   /* high: 5 V on b12 */
#define SOCKET_5V_FAULT  14   /* low: too much current on b12 */
```

- **3.3 V only.** An input may see at most 0.3 V more than the 3.3 V supply. A 5 V signal needs a level shifter.
- **I2C.** The 10 k resistors are enough for 100 kHz with short wires. For 400 kHz add about 3.3 k to 3V3 on SDA and SCL.
- **SPI.** Start at 10 MHz or less with jumper wires; the 100 ohm resistors and the wires round off the edges.
- **UART.** Cross the lines: the Core's TX goes to the device's RX.
- GPIO26 and 27 are also lines of the P4's second USB port. Do not use them for USB: the 100 ohm resistors are in the way.

## The other pins

| Pin | What it is | Limit |
| --- | --- | --- |
| b1, b2: 5 V in | Feeds the Core instead of its USB-C port. Joined on the Core. Use both. | 4.75 to 5.5 V, from a source for 3 A. The Core draws up to 1.7 A with full brightness and full sound |
| b12: 5 V out | For a device. **Off after a start**: the firmware sets GPIO13 high. GPIO14 goes low on an overload. | The switch limits between 524 and 638 mA; plan with 500 mA. On the Dock this pin only switches the light line's own supply on. While a device draws from b12, hold the sound to -6 dB, or the Core's input may reach its limit (2.00 A at the lowest) |
| a5: 3V3 | For sensors. Always on. It is the Core's own supply: a short circuit here stops the Core. | Calculated with 300 mA |
| a1, a4, a8, a12: GND | Return of all currents. Connect at least one, and one more beside 5 V in. | 3 A per contact |
| a9, a10: USB | The P4's high-speed USB, as host: camera, storage. The device's 5 V comes from b12. | Short, twisted pair |
| a2, a3, a6, a7: Ethernet | From the PHY, 10/100. **Without a transformer**: only for a board with magnetics, as the Dock has. Never straight to a network cable. | |
| a11: ID | A resistor to GND in the accessory tells the Core what is connected. 10 k to 3V3 on the Core, read by GPIO16. The Dock has 1 k. Leave it open for own experiments. | |

These pins cannot be reprogrammed as GPIO.

## Before you connect something

1. Take the 5 V away first: USB-C out, Dock off. Then plug.
2. Never feed 5 V into 3V3 or into a GPIO. That destroys the Core.
3. A device with a supply of its own must not hold a GPIO high while the Core is off: up to about 27 mA (calculated) would flow over the 100 ohm
   into the P4. Switch the device on after the Core, or drive the line open drain.
4. Do not connect 5 V out (b12) to 5 V in (b1, b2).
5. Support the Core's front with your hand flat on it when you push a 2 x 12 plug in, and pull it out straight.
6. Check `a1` before you put a 2 x 12 plug in. Turned by half a turn, 5 V in meets GND and ID.
7. The socket is not free while the Core is on the Dock: the Dock takes its place. It uses GPIO22 (b11) as the data line of its
   light line, 5 V out (b12) as its switch, GPIO12 (b8) as its fault line, 3V3 (a5) and GPIO20 (b9) for its temperature. Keep GPIO20 an input on the Dock.

Programs are loaded and logs are read over the USB-C port; the socket is not needed for that.

## Sources

- Schematic: `hardware/core/expansion.kicad_sch`; pins of the P4: `hardware/inputs/maratus-core-gpio-map.csv`
- Socket: `docs/reference/kinghelm_kh-2.54fh-2x12p-h5.0.pdf`
- P4: `docs/reference/esp32-p4_datasheet_en.pdf`, p. 36 and 37 (strapping pins), p. 89 (input levels)
- 5 V out: `docs/reference/tps2553.pdf`; ESD part: `docs/reference/tpd4e05u06.pdf`
